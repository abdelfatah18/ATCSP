from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import CustomerAccount, SupportAgent, User


@admin.register(SupportAgent)
class SupportAgentAdmin(UserAdmin):
    """Create / manage customer-service employees."""

    list_display = ("username", "first_name", "last_name", "email", "is_active")
    list_filter = ("is_active",)
    search_fields = ("username", "first_name", "last_name", "email")
    filter_horizontal = ()

    fieldsets = (
        (None, {"fields": ("username", "password")}),
        ("Personal info", {"fields": ("first_name", "last_name", "email")}),
        ("Status", {"fields": ("is_active",)}),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": (
                    "username",
                    "first_name",
                    "last_name",
                    "email",
                    "usable_password",
                    "password1",
                    "password2",
                ),
            },
        ),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).filter(role=User.Role.AGENT)

    def save_model(self, request, obj, form, change):
        obj.role = User.Role.AGENT
        obj.is_staff = True
        obj.is_superuser = False
        obj.customer = None
        super().save_model(request, obj, form, change)


@admin.register(CustomerAccount)
class CustomerAccountAdmin(UserAdmin):
    """Login accounts for subscribers. Each must point to a Customer."""

    list_display = ("username", "customer", "email", "is_active")
    list_filter = ("is_active",)
    list_select_related = ("customer",)
    search_fields = ("username", "email", "customer__full_name",
                     "customer__phone_number")
    filter_horizontal = ()

    fieldsets = (
        (None, {"fields": ("username", "password")}),
        ("Subscriber", {"fields": ("customer",)}),
        ("Status", {"fields": ("is_active",)}),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": (
                    "username",
                    "customer",
                    "usable_password",
                    "password1",
                    "password2",
                ),
            },
        ),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).filter(role=User.Role.CUSTOMER)

    def save_model(self, request, obj, form, change):
        obj.role = User.Role.CUSTOMER
        obj.is_staff = False
        obj.is_superuser = False
        super().save_model(request, obj, form, change)
