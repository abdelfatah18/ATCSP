from django.conf import settings
from django.db import models


class ChatSession(models.Model):
    STATUS_CHOICES = [
        ("active", "Active"),
        ("waiting", "Waiting"),
        ("closed", "Closed"),
    ]
    handoff_requested = models.BooleanField(default=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="chat_sessions",
    )

    assigned_agent = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_chat_sessions",
        limit_choices_to={"is_staff": True},
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="active",
    )

    started_at = models.DateTimeField(auto_now_add=True)

    ended_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    def __str__(self):
        return f"Session {self.id} - {self.user.username}"


class Message(models.Model):
    SENDER_CHOICES = [
    ("user", "User"),
    ("ai", "AI"),
    ("system", "System"),
    ("agent", "Agent"),
]

    session = models.ForeignKey(
        ChatSession,
        on_delete=models.CASCADE,
        related_name="messages",
    )

    sender = models.CharField(
        max_length=20,
        choices=SENDER_CHOICES,
    )

    content = models.TextField()

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.sender}: {self.content[:30]}"