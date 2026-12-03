from django.db import models

from billing.models import Package

class Customer(models.Model):

    LANGUAGE_CHOICES = [
        ("ar", "Arabic"),
        ("en", "English"),
    ]

    STATUS_CHOICES = [
        ("active", "Active"),
        ("suspended", "Suspended"),
    ]

    full_name = models.CharField(max_length=255)

    phone_number = models.CharField(
        max_length=20,
        unique=True
    )

    national_id = models.CharField(
        max_length=14,
        unique=True
    )

    email = models.EmailField(
        blank=True
    )

    language = models.CharField(
        max_length=10,
        choices=LANGUAGE_CHOICES,
        default="ar"
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="active"
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return self.full_name
    
class Subscription(models.Model):

    customer = models.OneToOneField(
        Customer,
        on_delete=models.CASCADE
    )

    package_name = models.CharField(
        max_length=100
    )
    package = models.ForeignKey(
    Package,
    on_delete=models.PROTECT,
    null=True,
    blank=True,
    related_name="subscriptions",
)

    remaining_data = models.FloatField()

    remaining_minutes = models.IntegerField()

    balance = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    renewal_date = models.DateField()

    def __str__(self):
        return self.package_name
    

class Complaint(models.Model):

    STATUS_CHOICES = [
        ("open", "Open"),
        ("closed", "Closed"),
    ]

    customer = models.ForeignKey(
        Customer,
        on_delete=models.CASCADE
    )

    title = models.CharField(
        max_length=255
    )

    description = models.TextField()

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="open"
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return self.title