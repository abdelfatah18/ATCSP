from datetime import date
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import patch

from django.test import TestCase

from ai_engine.v2.engine import AIEngineV2
from billing.models import Package
from chat.models import ChatSession, Message
from crm.models import Customer, Subscription
from knowledge.models import KnowledgeArticle
from users.models import User


def text_response(text):
    return SimpleNamespace(
        text=text,
        candidates=[
            SimpleNamespace(
                content=SimpleNamespace(
                    parts=[SimpleNamespace(function_call=None, text=text)]
                )
            )
        ],
    )


def call_response(*calls):
    parts = [
        SimpleNamespace(
            function_call=SimpleNamespace(name=name, args=args)
        )
        for name, args in calls
    ]
    return SimpleNamespace(
        text=None,
        candidates=[SimpleNamespace(content=SimpleNamespace(parts=parts))],
    )


class EngineBase(TestCase):
    def setUp(self):
        self.package = Package.objects.create(
            code="basic",
            name="Basic",
            price=Decimal("100.00"),
            data_capacity=10,
            minutes_capacity=200,
        )
        self.customer = Customer.objects.create(
            full_name="Ahmed Ali",
            phone_number="01000000000",
            national_id="12345678901234",
            language="ar",
        )
        self.subscription = Subscription.objects.create(
            customer=self.customer,
            package_name="Basic",
            package=self.package,
            remaining_data=1.5,
            remaining_minutes=20,
            balance=Decimal("250.00"),
            renewal_date=date(2026, 1, 31),
        )
        self.user = User.objects.create_user(
            username="ahmed", password="x", customer=self.customer
        )
        self.session = ChatSession.objects.create(
            user=self.user, status="active"
        )

    def run_engine(self, message, *responses):
        with patch(
            "ai_engine.v2.engine.AIEngineV2.provider.generate",
            side_effect=list(responses),
        ) as generate:
            result = AIEngineV2.process(
                self.session.id, self.customer.phone_number, message
            )
        return result, generate


class EngineTests(EngineBase):
    def test_plain_reply(self):
        result, generate = self.run_engine(
            "ازيك", text_response("أهلاً يا أحمد")
        )

        self.assertEqual(result, {"response": "أهلاً يا أحمد"})
        # persona + customer data go in the system instruction
        instruction = generate.call_args.kwargs["system_instruction"]
        self.assertIn("Ahmed Ali", instruction)
        self.assertIn("250.00", instruction)

    def test_tool_result_is_sent_back_to_model(self):
        result, generate = self.run_engine(
            "رصيدي كام؟",
            call_response(("get_balance", {})),
            text_response("رصيدك 250 جنيه"),
        )

        self.assertEqual(result["response"], "رصيدك 250 جنيه")
        self.assertEqual(generate.call_count, 2)

    def test_knowledge_is_injected_into_instruction(self):
        KnowledgeArticle.objects.create(
            title="تجديد الباقة",
            category="packages",
            question="ازاي أجدد باقتي؟",
            answer="من الشات بعد التأكيد",
            keywords="تجديد باقة",
            language="ar",
        )

        _, generate = self.run_engine(
            "ازاي اجدد الباقة", text_response("تمام")
        )

        self.assertIn(
            "من الشات بعد التأكيد",
            generate.call_args.kwargs["system_instruction"],
        )

    def test_history_excludes_system_messages_and_current_message(self):
        Message.objects.create(session=self.session, sender="ai", content="hi")
        Message.objects.create(session=self.session, sender="system", content="HUMAN_HANDOFF: x")
        Message.objects.create(session=self.session, sender="user", content="current")

        _, generate = self.run_engine("current", text_response("ok"))

        contents = generate.call_args.args[0]
        texts = [c.parts[0].text for c in contents]
        self.assertEqual(texts, ["hi", "current"])

    def test_unknown_tool_does_not_crash(self):
        result, _ = self.run_engine(
            "x",
            call_response(("does_not_exist", {})),
            text_response("آسف"),
        )
        self.assertEqual(result["response"], "آسف")

    def test_empty_model_reply_gets_fallback(self):
        result, _ = self.run_engine("x", text_response(""))
        self.assertTrue(result["response"])

    def test_tool_round_limit(self):
        responses = [call_response(("get_balance", {}))] * 7
        result, generate = self.run_engine("x", *responses)

        self.assertEqual(generate.call_count, AIEngineV2.MAX_TOOL_ROUNDS + 1)
        self.assertTrue(result["response"])

    def test_unknown_phone_number(self):
        result = AIEngineV2.process(self.session.id, "0199999999", "hi")
        self.assertIn("لم نتمكن", result["response"])


class RenewalTests(EngineBase):
    def test_renewal_without_confirmation_charges_nothing(self):
        result, generate = self.run_engine(
            "جدد الباقة",
            call_response(("renew_package", {})),
            text_response("الباقة 100 جنيه، أجددها؟"),
        )

        self.subscription.refresh_from_db()
        self.assertEqual(self.subscription.balance, Decimal("250.00"))
        self.assertEqual(result["response"], "الباقة 100 جنيه، أجددها؟")
        self.assertEqual(generate.call_count, 2)

    def test_confirmed_renewal_charges_and_reports_exact_figures(self):
        result, generate = self.run_engine(
            "أيوه جدد",
            call_response(("renew_package", {"customer_confirmed": True})),
        )

        self.subscription.refresh_from_db()
        self.assertEqual(self.subscription.balance, Decimal("150.00"))
        self.assertEqual(self.subscription.remaining_data, 10)
        self.assertEqual(self.subscription.renewal_date, date(2026, 2, 28))
        self.assertIn("150.00", result["response"])
        self.assertEqual(generate.call_count, 1)  # no second model call

    def test_insufficient_balance_goes_back_to_model(self):
        self.subscription.balance = Decimal("10.00")
        self.subscription.save()

        result, _ = self.run_engine(
            "أيوه",
            call_response(("renew_package", {"customer_confirmed": True})),
            text_response("رصيدك مش كفاية"),
        )

        self.subscription.refresh_from_db()
        self.assertEqual(self.subscription.balance, Decimal("10.00"))
        self.assertEqual(result["response"], "رصيدك مش كفاية")

    def test_renewal_mixed_with_other_calls_is_rejected(self):
        result, _ = self.run_engine(
            "x",
            call_response(
                ("renew_package", {"customer_confirmed": True}),
                ("get_balance", {}),
            ),
        )

        self.subscription.refresh_from_db()
        self.assertEqual(self.subscription.balance, Decimal("250.00"))
        self.assertTrue(result["response"])


class HandoffTests(EngineBase):
    @patch("queue_manager.handoff_service.release_chat_slot")
    def test_ai_can_hand_off_to_human(self, release):
        result, generate = self.run_engine(
            "أنا زهقت",
            call_response(("request_human_agent", {"reason": "angry"})),
        )

        self.session.refresh_from_db()
        self.assertTrue(result["handoff"])
        self.assertEqual(result["status"], "waiting")
        self.assertTrue(self.session.handoff_requested)
        self.assertEqual(self.session.status, "waiting")
        self.assertEqual(generate.call_count, 1)
        self.assertIn("Ahmed", result["response"])


class ComplaintToolTests(EngineBase):
    def test_complaint_is_saved(self):
        result, _ = self.run_engine(
            "x",
            call_response(
                (
                    "create_complaint",
                    {"title": "النت بطيء", "description": "من يومين"},
                )
            ),
            text_response("سجلت الشكوى"),
        )

        self.assertEqual(self.customer.complaint_set.count(), 1)
        self.assertEqual(result["response"], "سجلت الشكوى")
