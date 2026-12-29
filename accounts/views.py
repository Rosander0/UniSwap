import json
import re
import secrets
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model, login
from django.contrib.auth.views import LoginView, LogoutView
from django.core.mail import send_mail
from django.db.models import Avg, Count
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils.http import url_has_allowed_host_and_scheme
from django.views import View
from django.views.generic import CreateView, DetailView, TemplateView

from .forms import CompleteProfileForm, SignUpForm
from .mixins import VerifiedRequiredMixin
from .models import Campus, PERSONAL_EMAIL_DOMAINS
from .tokens import generate_verification_token, verify_token

User = get_user_model()


class SignUpView(CreateView):
    form_class = SignUpForm
    template_name = "accounts/signup.html"
    success_url = reverse_lazy("listings:list")

    def form_valid(self, form):
        user = form.save()
        if getattr(settings, "REQUIRE_EMAIL_VERIFICATION", False):
            token = generate_verification_token(user)
            verify_url = self.request.build_absolute_uri(
                reverse("accounts:verify", kwargs={"token": token})
            )
            send_mail(
                subject="Verify your UniSwap Campus Account",
                message=f"Please verify your college email: {verify_url}",
                from_email=None,
                recipient_list=[user.college_email],
                fail_silently=False,
            )
        # Direct login: verification is disabled / dummy
        login(self.request, user)
        messages.success(
            self.request,
            f"Account created successfully! Welcome to UniSwap, {user.username}.",
        )
        return redirect("listings:list")


class VerifyEmailView(View):
    def get(self, request, token):
        user = verify_token(token)
        if user:
            user.is_email_verified = True
            user.save(update_fields=["is_email_verified"])
            messages.success(
                request,
                f"Thank you, {user.username}! Your college email has been verified. You now have full access to UniSwap.",
            )
            return redirect("accounts:login")
        messages.error(
            request,
            "This verification link is invalid or has expired. Please sign up again or contact campus support.",
        )
        return render(request, "accounts/verify_failed.html", status=400)


class VerifyNoticeView(TemplateView):
    template_name = "accounts/verify_notice.html"


class ResendVerificationView(View):
    def post(self, request):
        if not request.user.is_authenticated:
            return redirect("accounts:login")
        if request.user.is_email_verified:
            messages.info(request, "Your email is already verified.")
            return redirect("listings:list")

        token = generate_verification_token(request.user)
        verify_url = request.build_absolute_uri(
            reverse("accounts:verify", kwargs={"token": token})
        )
        send_mail(
            subject="Verify your UniSwap Campus Account",
            message=f"Please verify your email: {verify_url}",
            from_email=None,
            recipient_list=[request.user.college_email],
            fail_silently=False,
        )
        messages.info(request, "A fresh verification link was sent to your email.")
        return redirect("accounts:verify_notice")


class ProfileDetailView(VerifiedRequiredMixin, DetailView):
    model = User
    template_name = "accounts/profile.html"
    context_object_name = "profile_user"
    pk_url_kwarg = "pk"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        profile_user = self.object

        # Calculate average rating using aggregate
        from reviews.models import Review
        from listings.models import Listing

        stats = Review.objects.filter(reviewee=profile_user).aggregate(
            avg_rating=Avg("rating"),
            total_reviews=Count("id"),
        )
        context["avg_rating"] = stats["avg_rating"]
        context["total_reviews"] = stats["total_reviews"]
        context["recent_reviews"] = (
            Review.objects.filter(reviewee=profile_user)
            .select_related("reviewer", "transaction__listing")
            .order_by("-created_at")[:10]
        )
        context["active_listings"] = Listing.objects.filter(
            seller=profile_user, status="Active"
        ).order_by("-created_at")
        return context


def _fetch_google_userinfo(code, redirect_uri):
    """Exchange OAuth authorization code for Google userinfo dict."""
    token_data = urlencode({
        "code": code,
        "client_id": settings.GOOGLE_OAUTH_CLIENT_ID,
        "client_secret": settings.GOOGLE_OAUTH_CLIENT_SECRET,
        "redirect_uri": redirect_uri,
        "grant_type": "authorization_code",
    }).encode("utf-8")
    token_req = Request(
        "https://oauth2.googleapis.com/token",
        data=token_data,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    with urlopen(token_req, timeout=10) as resp:
        access_token = json.loads(resp.read().decode("utf-8")).get("access_token")
    if not access_token:
        raise ValueError("Missing access_token in Google response")

    info_req = Request(
        "https://openidconnect.googleapis.com/v1/userinfo",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    with urlopen(info_req, timeout=10) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _unique_username_for_email(email):
    base = re.sub(r"[^a-zA-Z0-9_]", "_", email.split("@")[0]).strip("_")[:120] or "student"
    candidate = base
    n = 1
    while User.objects.filter(username__iexact=candidate).exists():
        candidate = f"{base}_{n}"
        n += 1
    return candidate


class GoogleLoginView(View):
    def get(self, request):
        if not settings.GOOGLE_OAUTH_CLIENT_ID or not settings.GOOGLE_OAUTH_CLIENT_SECRET:
            messages.warning(
                request,
                "Google login is not configured yet. Set GOOGLE_OAUTH_CLIENT_ID and GOOGLE_OAUTH_CLIENT_SECRET in your environment.",
            )
            return redirect("accounts:login")

        state = secrets.token_urlsafe(32)
        request.session["google_oauth_state"] = state
        next_url = request.GET.get("next", "")
        if next_url and url_has_allowed_host_and_scheme(
            next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
        ):
            request.session["google_oauth_next"] = next_url

        redirect_uri = request.build_absolute_uri(reverse("accounts:google_callback"))
        params = urlencode({
            "client_id": settings.GOOGLE_OAUTH_CLIENT_ID,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": "openid email profile",
            "state": state,
            "prompt": "select_account",
        })
        return redirect(f"https://accounts.google.com/o/oauth2/v2/auth?{params}")


class GoogleCallbackView(View):
    def get(self, request):
        expected_state = request.session.pop("google_oauth_state", "")
        next_url = request.session.pop("google_oauth_next", "")
        state = request.GET.get("state", "")
        code = request.GET.get("code", "")

        if request.GET.get("error") or not code or not expected_state or not secrets.compare_digest(expected_state, state):
            messages.error(request, "Google sign-in was cancelled or could not be verified. Please try again.")
            return redirect("accounts:login")

        redirect_uri = request.build_absolute_uri(reverse("accounts:google_callback"))
        try:
            userinfo = _fetch_google_userinfo(code, redirect_uri)
        except (URLError, ValueError, OSError):
            messages.error(request, "Could not complete Google sign-in. Please try again.")
            return redirect("accounts:login")

        email = (userinfo.get("email") or "").strip().lower()
        if not email or "@" not in email or not userinfo.get("email_verified"):
            messages.error(request, "Your Google account must have a verified email address.")
            return redirect("accounts:login")

        domain = email.split("@")[-1]
        campus = Campus.resolve_for_email(email, allow_personal_unset=True)
        if not campus and not (getattr(settings, "ALLOW_ANY_EMAIL_DOMAIN", True) and domain in PERSONAL_EMAIL_DOMAINS):
            messages.error(request, f"The email domain '@{domain}' is not registered with any supported campus.")
            return redirect("accounts:login")

        user = User.objects.filter(college_email__iexact=email).first() or User.objects.filter(email__iexact=email).first()
        if user:
            updates = []
            if not user.is_email_verified:
                user.is_email_verified = True
                updates.append("is_email_verified")
            if not user.campus_id and campus:
                user.campus = campus
                updates.append("campus")
            if updates:
                user.save(update_fields=updates)
        else:
            user = User(
                username=_unique_username_for_email(email),
                college_email=email,
                email=email,
                first_name=(userinfo.get("given_name") or "")[:150],
                last_name=(userinfo.get("family_name") or "")[:150],
                campus=campus,
                is_email_verified=True,
                is_profile_complete=False,
            )
            user.set_unusable_password()
            user.save()

        login(request, user, backend="django.contrib.auth.backends.ModelBackend")
        safe_next = (
            next_url
            if next_url
            and url_has_allowed_host_and_scheme(
                next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
            )
            else ""
        )
        if not user.is_profile_complete:
            messages.info(
                request,
                "Welcome! Please finish your campus profile (name, college, department, and year) before making transactions.",
            )
            complete_url = reverse("accounts:complete_profile")
            if safe_next:
                return redirect(f"{complete_url}?{urlencode({'next': safe_next})}")
            return redirect(complete_url)

        messages.success(request, f"Signed in with Google as @{user.username}.")
        return redirect(safe_next or "listings:list")


class CompleteProfileView(VerifiedRequiredMixin, View):
    def get(self, request):
        form = CompleteProfileForm(instance=request.user)
        return render(
            request,
            "accounts/complete_profile.html",
            {"form": form, "next": request.GET.get("next", "")},
        )

    def post(self, request):
        form = CompleteProfileForm(request.POST, instance=request.user)
        next_url = request.POST.get("next", "") or request.GET.get("next", "")
        if form.is_valid():
            form.save()
            messages.success(request, "Profile saved. You can now request and complete deals.")
            if next_url and url_has_allowed_host_and_scheme(
                next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
            ):
                return redirect(next_url)
            return redirect("listings:list")
        return render(
            request,
            "accounts/complete_profile.html",
            {"form": form, "next": next_url},
        )
