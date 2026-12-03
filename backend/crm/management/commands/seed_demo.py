from datetime import date, timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand

from billing.models import Package
from crm.models import Customer, Subscription
from users.models import User

PASSWORD = "Demo@12345"


class Command(BaseCommand):
    help = "Create demo data: a package, a customer with a login, and a support agent."

    def handle(self, *args, **options):
        package, _ = Package.objects.get_or_create(
            code="demo-basic",
            defaults=dict(
                name="باقة الأساسية",
                price=Decimal("100.00"),
                data_capacity=10,
                minutes_capacity=200,
            ),
        )

        customer, _ = Customer.objects.get_or_create(
            phone_number="01099999999",
            defaults=dict(
                full_name="عميل تجريبي",
                national_id="29999999999999",
                language="ar",
            ),
        )

        Subscription.objects.get_or_create(
            customer=customer,
            defaults=dict(
                package_name=package.name,
                package=package,
                remaining_data=3.5,
                remaining_minutes=45,
                balance=Decimal("250.00"),
                renewal_date=date.today() + timedelta(days=12),
            ),
        )

        if not User.objects.filter(username="demo_customer").exists():
            User.objects.create_user(
                username="demo_customer", password=PASSWORD, customer=customer
            )

        if not User.objects.filter(username="demo_agent").exists():
            User.objects.create_user(
                username="demo_agent",
                password=PASSWORD,
                first_name="موظف",
                last_name="تجريبي",
                is_staff=True,
            )

        self.stdout.write(self.style.SUCCESS(
            f"Demo ready.\n  customer: demo_customer / {PASSWORD}  (http://localhost:5173)\n"
            f"  agent:    demo_agent / {PASSWORD}  (http://localhost:5173/staff)"
        ))
