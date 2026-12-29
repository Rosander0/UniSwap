import re
from django import forms
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from .models import Campus, PERSONAL_EMAIL_DOMAINS

User = get_user_model()


class SignUpForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput(attrs={"placeholder": "Password"}), min_length=8)
    password_confirm = forms.CharField(widget=forms.PasswordInput(attrs={"placeholder": "Confirm Password"}), label="Confirm Password")

    class Meta:
        model = User
        fields = ["username", "college_email", "department", "year"]
        widgets = {
            "username": forms.TextInput(attrs={"placeholder": "Choose a username"}),
            "college_email": forms.EmailInput(attrs={"placeholder": "you@campus.edu or your email"}),
            "department": forms.TextInput(attrs={"placeholder": "e.g., Computer Science"}),
            "year": forms.TextInput(attrs={"placeholder": "e.g., Sophomore, 2026"}),
        }

    def clean_college_email(self):
        email = self.cleaned_data.get("college_email", "").strip().lower()
        if "@" not in email:
            raise ValidationError("Enter a valid email address.")
        domain = email.split("@")[-1]
        campus = Campus.resolve_for_email(email)
        if not campus:
            raise ValidationError(
                f"The email domain '@{domain}' is not registered with any supported campus."
            )

        if User.objects.filter(college_email__iexact=email).exists():
            raise ValidationError("An account with this college email already exists.")

        self.campus = campus
        return email

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        password_confirm = cleaned_data.get("password_confirm")

        if password and password_confirm and password != password_confirm:
            self.add_error("password_confirm", "Passwords do not match.")

        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password"])
        user.email = self.cleaned_data["college_email"]
        user.campus = self.campus
        user.is_email_verified = True
        user.is_profile_complete = bool(user.department.strip() and user.year.strip())
        if commit:
            user.save()
        return user


class CompleteProfileForm(forms.ModelForm):
    first_name = forms.CharField(
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={"placeholder": "First name"}),
    )
    last_name = forms.CharField(
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={"placeholder": "Last name"}),
    )
    campus = forms.ModelChoiceField(
        queryset=Campus.objects.all(),
        required=False,
        empty_label="Select your college / university",
    )
    other_campus = forms.CharField(
        max_length=150,
        required=False,
        label="Or enter your college name",
        widget=forms.TextInput(attrs={"placeholder": "Only if your college isn't listed above"}),
    )
    department = forms.CharField(
        max_length=100,
        required=True,
        widget=forms.TextInput(attrs={"placeholder": "e.g., Computer Science"}),
    )
    year = forms.CharField(
        max_length=20,
        required=True,
        widget=forms.TextInput(attrs={"placeholder": "e.g., Sophomore, 2026"}),
    )

    class Meta:
        model = User
        fields = ["username", "first_name", "last_name", "campus", "department", "year"]
        widgets = {
            "username": forms.TextInput(attrs={"placeholder": "Choose a username"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["campus"].queryset = Campus.objects.exclude(
            email_domain__in=PERSONAL_EMAIL_DOMAINS
        )
        if self.instance and self.instance.campus and self.instance.campus.email_domain.lower() in PERSONAL_EMAIL_DOMAINS:
            self.initial["campus"] = None

    def clean(self):
        cleaned = super().clean()
        campus = cleaned.get("campus")
        other = (cleaned.get("other_campus") or "").strip()
        if not campus and not other:
            self.add_error("campus", "Select your college or enter your college name below.")
        return cleaned

    def save(self, commit=True):
        user = super().save(commit=False)
        other = (self.cleaned_data.get("other_campus") or "").strip()
        if other:
            existing = Campus.objects.filter(name__iexact=other).first()
            if existing:
                user.campus = existing
            else:
                slug = re.sub(r"[^a-z0-9]+", "-", other.lower()).strip("-")[:60] or "college"
                domain = f"{slug}.campus.local"
                n = 1
                while Campus.objects.filter(email_domain__iexact=domain).exists():
                    domain = f"{slug}-{n}.campus.local"
                    n += 1
                user.campus = Campus.objects.create(name=other, email_domain=domain)
        user.first_name = self.cleaned_data["first_name"].strip()
        user.last_name = self.cleaned_data["last_name"].strip()
        user.department = self.cleaned_data["department"].strip()
        user.year = self.cleaned_data["year"].strip()
        user.is_profile_complete = True
        if commit:
            user.save()
        return user
