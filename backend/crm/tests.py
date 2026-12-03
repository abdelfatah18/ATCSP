from datetime import date, timedelta
from decimal import Decimal

from django.test import TestCase

from billing.models import Package
from crm.models import Complaint, Customer, Subscription
from users.models import User


class CustomerSelfServiceTests(TestCase):
    def setUp(self):
        self.package = Package.objects.create(
            code="basic", name="Basic", price=Decimal("100.00"),
            data_capacity=10, minutes_capacity=200,
        )
        Package.objects.create(
            code="old", name="Old", price=Decimal("50.00"),
            data_capacity=1, minutes_capacity=10, is_active=False,
        )
        self.customer = Customer.objects.create(
            full_name="Ahmed Ali", phone_number="01000000000",
            national_id="12345678901234", language="ar",
        )
        self.subscription = Subscription.objects.create(
            customer=self.customer, package_name="Basic",
            package=self.package, remaining_data=2.5, remaining_minutes=30,
            balance=Decimal("250.00"),
            renewal_date=date.today() + timedelta(days=5),
        )
        self.user = User.objects.create_user(
            username="cust", password="pw", customer=self.customer
        )
        self.client.force_login(self.user)

    def test_overview(self):
        data = self.client.get("/api/crm/me/overview/").json()

        self.assertEqual(data["customer"]["name"], "Ahmed Ali")
        self.assertEqual(data["subscription"]["balance"], "250.00")
        self.assertEqual(data["subscription"]["data_capacity"], 10)
        self.assertEqual(data["subscription"]["days_left"], 5)
        # inactive packages are hidden, the current one is flagged
        self.assertEqual([p["name"] for p in data["packages"]], ["Basic"])
        self.assertTrue(data["packages"][0]["current"])

    def test_renew_charges_balance(self):
        response = self.client.post("/api/crm/me/renew/")

        self.assertEqual(response.status_code, 200)
        self.subscription.refresh_from_db()
        self.assertEqual(self.subscription.balance, Decimal("150.00"))
        self.assertEqual(self.subscription.remaining_data, 10)

    def test_renew_without_balance_returns_arabic_error(self):
        self.subscription.balance = Decimal("5.00")
        self.subscription.save()

        response = self.client.post("/api/crm/me/renew/")

        self.assertEqual(response.status_code, 400)
        self.assertIn("رصيدك", response.json()["error"])

    def test_create_complaint(self):
        response = self.client.post(
            "/api/crm/me/complaints/",
            {"title": "النت بطيء", "description": "من يومين"},
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(Complaint.objects.filter(customer=self.customer).count(), 1)

    def test_complaint_requires_fields(self):
        response = self.client.post(
            "/api/crm/me/complaints/", {"title": " "},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)

    def test_agent_cannot_use_customer_api(self):
        agent = User.objects.create_user(
            username="agent", password="pw", is_staff=True
        )
        self.client.force_login(agent)

        self.assertEqual(
            self.client.get("/api/crm/me/overview/").status_code, 403
        )

    def test_anonymous_is_rejected(self):
        self.client.logout()
        self.assertIn(
            self.client.get("/api/crm/me/overview/").status_code, (401, 403)
        )
