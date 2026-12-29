from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models


PERSONAL_EMAIL_DOMAINS = frozenset({
    "gmail.com",
    "googlemail.com",
    "yahoo.com",
    "outlook.com",
    "hotmail.com",
    "live.com",
    "icloud.com",
    "proton.me",
    "protonmail.com",
})


class Campus(models.Model):
    name = models.CharField(max_length=150, unique=True)
    email_domain = models.CharField(
        max_length=100,
        unique=True,
        help_text="Campus email domain (e.g., campus.edu, stanford.edu)",
    )

    class Meta:
        verbose_name_plural = "Campuses"
        ordering = ["name"]

    def __str__(self):
        return self.name

    @classmethod
    def resolve_for_email(cls, email, allow_personal_unset=False):
        domain = email.split("@")[-1].strip().lower()
        campus = cls.objects.filter(email_domain__iexact=domain).first()
        if campus or not getattr(settings, "ALLOW_ANY_EMAIL_DOMAIN", True):
            return campus
        if allow_personal_unset and domain in PERSONAL_EMAIL_DOMAINS:
            return None
        domain_prefix = domain.split(".")[0]
        campus_name = f"{domain_prefix.upper() if len(domain_prefix) <= 4 else domain_prefix.capitalize()} Campus"
        if cls.objects.filter(name=campus_name).exists():
            campus_name = f"{campus_name} ({domain})"
        return cls.objects.create(name=campus_name, email_domain=domain)


class User(AbstractUser):
    college_email = models.EmailField(
        unique=True,
        help_text="Institutional email address required for campus verification",
    )
    is_email_verified = models.BooleanField(
        default=False,
        help_text="Indicates whether the user has verified their college email",
    )
    campus = models.ForeignKey(
        Campus,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="users",
    )
    department = models.CharField(max_length=100, blank=True)
    year = models.CharField(max_length=20, blank=True)
    is_profile_complete = models.BooleanField(
        default=True,
        help_text="Indicates whether the user has completed required profile details to transact",
    )

    def __str__(self):
        return self.username or self.college_email
