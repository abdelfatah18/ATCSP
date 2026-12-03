from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.db import models


class User(AbstractUser):
    """
    One login table, three clearly separated kinds of account:

    - customer: a subscriber. MUST be linked to a CRM Customer.
    - agent:    a support employee who answers chats. Never linked to a
                Customer (an agent cannot also be a customer).
    - admin:    a superuser who manages the system.
    """

    class Role(models.TextChoices):
        CUSTOMER = "customer", "Customer"
        AGENT = "agent", "Support agent"
        ADMIN = "admin", "Administrator"

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.CUSTOMER,
    )

    customer = models.OneToOneField(
        "crm.Customer",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="user_account",
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.username

    # Keep role and the legacy flags consistent, whatever created the user
    # (admin form, createsuperuser, shell, tests).
    def _sync_role(self):
        if self.is_superuser:
            self.role = self.Role.ADMIN
        elif self.role == self.Role.CUSTOMER and self.is_staff:
            # Anyone flagged as staff is an agent, never a customer.
            self.role = self.Role.AGENT

        if self.role in (self.Role.AGENT, self.Role.ADMIN):
            self.is_staff = True
            self.customer = None
        else:
            self.is_staff = False

    def clean(self):
        super().clean()

        if self.role == self.Role.CUSTOMER and self.customer_id is None:
            raise ValidationError(
                {"customer": "A customer account must be linked to a customer."}
            )

        if self.role in (self.Role.AGENT, self.Role.ADMIN) and self.customer_id:
            raise ValidationError(
                {"customer": "Agents and administrators cannot be linked to a customer."}
            )

    def save(self, *args, **kwargs):
        self._sync_role()

        update_fields = kwargs.get("update_fields")
        if update_fields is not None:
            kwargs["update_fields"] = set(update_fields) | {
                "role", "is_staff", "customer",
            }

        super().save(*args, **kwargs)


class CustomerAccount(User):
    """Admin-only view: login accounts of subscribers."""

    class Meta:
        proxy = True
        verbose_name = "customer account"
        verbose_name_plural = "Customer accounts (subscribers)"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self._state.adding and self.pk is None:
            self.role = User.Role.CUSTOMER


class SupportAgent(User):
    """Admin-only view: employees who answer customers' chats."""

    class Meta:
        proxy = True
        verbose_name = "support agent"
        verbose_name_plural = "Support agents (customer service staff)"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self._state.adding and self.pk is None:
            self.role = User.Role.AGENT
            self.is_staff = True
