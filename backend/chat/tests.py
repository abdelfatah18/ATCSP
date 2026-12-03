
from unittest.mock import patch

from django.test import TestCase

from users.models import User
from chat.models import ChatSession, Message


class SendMessageAPITests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="chat_test_user",
            password="test_password",
        )

        self.session = ChatSession.objects.create(
            user=self.user,
            status="active",
        )
        self.client.force_login(self.user)

        self.url = "/api/chat/send/"

        self.payload = {
            "session_id": self.session.id,
            "phone_number": "01000000000",
            "message": "Hello",
        }

    @patch("chat.views.AIEngineV2.process")
    def test_send_message_saves_user_and_ai_messages(
        self,
        mock_process,
    ):
        mock_process.return_value = {
            "response": "Hello! How can I help you?"
        }

        response = self.client.post(
            self.url,
            self.payload,
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.json(),
            {
                "response": "Hello! How can I help you?"
            },
        )

        mock_process.assert_called_once_with(
            session_id=self.session.id,
            phone_number="01000000000",
            message="Hello",
        )

        messages = Message.objects.filter(
            session=self.session
        ).order_by("created_at")

        self.assertEqual(messages.count(), 2)

        self.assertEqual(
            messages[0].sender,
            "user",
        )
        self.assertEqual(
            messages[0].content,
            "Hello",
        )

        self.assertEqual(
            messages[1].sender,
            "ai",
        )
        self.assertEqual(
            messages[1].content,
            "Hello! How can I help you?",
        )

    @patch("chat.views.AIEngineV2.process")
    def test_invalid_payload_returns_400(
        self,
        mock_process,
    ):
        invalid_payload = {
            "session_id": self.session.id,
            "phone_number": "01000000000",
        }

        response = self.client.post(
            self.url,
            invalid_payload,
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)

        mock_process.assert_not_called()

        self.assertEqual(
            Message.objects.filter(
                session=self.session
            ).count(),
            0,
        )

    @patch("chat.views.AIEngineV2.process")
    def test_ai_response_is_saved_and_returned(
        self,
        mock_process,
    ):
        mock_process.return_value = {
            "response": "Your balance is 100."
        }

        response = self.client.post(
            self.url,
            self.payload,
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)

        ai_message = Message.objects.get(
            session=self.session,
            sender="ai",
        )

        self.assertEqual(
            ai_message.content,
            "Your balance is 100.",
        )

        self.assertEqual(
            response.json()["response"],
            ai_message.content,
        )
        
    @patch("chat.views.AIEngineV2.process")
    def test_nonexistent_session_returns_404(self, mock_process):
        self.client.raise_request_exception = False

        payload = {
            **self.payload,
            "session_id": self.session.id + 100000,
        }

        response = self.client.post(
            self.url,
            payload,
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 404)
        mock_process.assert_not_called()
        self.assertEqual(
            Message.objects.filter(session=self.session).count(),
            0,
        )
        
    
    @patch("chat.views.AIEngineV2.process")
    def test_ai_failure_returns_503_and_does_not_save_ai_message(
        self,
        mock_process,
    ):
        self.client.raise_request_exception = False
        mock_process.side_effect = RuntimeError(
            "Simulated AI provider failure"
        )

        response = self.client.post(
            self.url,
            self.payload,
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 503)
        mock_process.assert_called_once()

        messages = Message.objects.filter(
            session=self.session
        )

        self.assertEqual(messages.count(), 1)
        self.assertTrue(
            messages.filter(
                sender="user",
                content="Hello",
            ).exists()
        )
        self.assertFalse(
            messages.filter(sender="ai").exists()
        )
        
    @patch("chat.views.AIEngineV2.process")
    def test_cannot_send_message_to_another_users_session(
        self,
        mock_process,
    ):
        other_user = User.objects.create_user(
            username="another_chat_user",
            password="another_test_password",
        )

        other_session = ChatSession.objects.create(
            user=other_user,
            status="active",
        )
        mock_process.return_value = {
        "response": "Test AI response"
    }

        payload = {
            **self.payload,
            "session_id": other_session.id,
        }

        response = self.client.post(
            self.url,
            payload,
            content_type="application/json",
        )

        mock_process.assert_not_called()

        self.assertEqual(
            Message.objects.filter(
                session=other_session,
            ).count(),
            0,
        )