from rest_framework import serializers

from .models import ChatSession, Message


class ChatSessionSerializer(serializers.ModelSerializer):
    customer_name = serializers.SerializerMethodField()

    def get_customer_name(self, obj):
        customer = getattr(obj.user, "customer", None)
        return customer.full_name if customer else obj.user.username

    class Meta:
        model = ChatSession
        fields = "__all__"
        read_only_fields = (
            "id",
            "user",
            "assigned_agent",
            "status",
            "started_at",
            "ended_at",
        )


class MessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Message
        fields = "__all__"
        read_only_fields = (
            "id",
            "session",
            "sender",
            "content",
            "created_at",
        )


class SendMessageSerializer(serializers.Serializer):
    session_id = serializers.IntegerField()
    message = serializers.CharField(
        allow_blank=False,
        trim_whitespace=True,
    )