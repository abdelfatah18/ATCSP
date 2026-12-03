from django.core.exceptions import ValidationError
from django.test import TestCase

from crm.models import Customer
from users.models import CustomerAccount, SupportAgent, User


def make_customer(phone="01000000000", national_id="12345678901234"):
    return Customer.objects.create(
        full_name="Ahmed Ali", phone_number=phone, national_id=national_id
    )


class RoleTests(TestCase):
    def test_default_is_customer_and_needs_customer_link(self):
        user = User(username="u1")
        with self.assertRaises(ValidationError):
            user.full_clean(exclude=["password"])

    def test_staff_flag_makes_an_agent_and_drops_customer_link(self):
        customer = make_customer()
        user = User.objects.create_user(
            username="agent1", password="x", is_staff=True, customer=customer
        )
        self.assertEqual(user.role, User.Role.AGENT)
        self.assertIsNone(user.customer)

    def test_superuser_is_admin(self):
        user = User.objects.create_superuser("root", "r@x.com", "x")
        self.assertEqual(user.role, User.Role.ADMIN)
        self.assertTrue(user.is_staff)

    def test_support_agent_proxy_defaults(self):
        agent = SupportAgent(username="a2")
        self.assertEqual(agent.role, User.Role.AGENT)
        self.assertTrue(agent.is_staff)

    def test_customer_account_is_never_staff(self):
        user = CustomerAccount(
            username="c1", customer=make_customer(), is_staff=True
        )
        user.save()
        # staff flag wins: a staff account is an agent, not a customer
        self.assertEqual(user.role, User.Role.AGENT)


class LoginPortalTests(TestCase):
    def setUp(self):
        self.customer_user = User.objects.create_user(
            username="cust", password="pw", customer=make_customer()
        )
        self.agent = User.objects.create_user(
            username="agent", password="pw", is_staff=True
        )

    def login(self, username, portal):
        return self.client.post(
            "/api/users/login/",
            {"username": username, "password": "pw", "portal": portal},
            content_type="application/json",
        ).json()

    def test_customer_in_customer_portal(self):
        data = self.login("cust", "customer")
        self.assertTrue(data["success"])
        self.assertEqual(data["role"], "customer")

    def test_agent_in_staff_portal(self):
        data = self.login("agent", "staff")
        self.assertTrue(data["success"])
        self.assertEqual(data["role"], "agent")

    def test_wrong_portal_is_rejected(self):
        self.assertEqual(
            self.login("agent", "customer")["reason"], "staff_account"
        )
        self.assertEqual(
            self.login("cust", "staff")["reason"], "customer_account"
        )

    def test_bad_password(self):
        data = self.client.post(
            "/api/users/login/",
            {"username": "cust", "password": "nope", "portal": "customer"},
            content_type="application/json",
        ).json()
        self.assertFalse(data["success"])
