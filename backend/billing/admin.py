
from django.contrib import admin
from .models import Package


@admin.register(Package)
class PackageAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "code",
        "price",
        "data_capacity",
        "minutes_capacity",
        "validity_days",
        "is_active",
    )

    list_filter = ("is_active",)
    search_fields = ("name", "code")