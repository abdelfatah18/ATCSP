
from django.db import transaction
from django.shortcuts import get_object_or_404, render
from django.views.decorators.csrf import ensure_csrf_cookie
from django.utils import timezone
import logging
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import ChatSession, Message
from .serializers import (
    ChatSessionSerializer,
    MessageSerializer,
    SendMessageSerializer,
)

from queue_manager.queue_service import (
    reserve_chat_slot,
    release_chat_slot,
)
from queue_manager.handoff_service import HumanHandoffService
from ai_engine.v2.engine import AIEngineV2
logger = logging.getLogger(__name__)

def is_agent(user):
    return user.is_authenticated and user.is_staff


def _welcome_text(customer):
    first_name = (customer.full_name or "").split(" ")[0]

    if customer.language == "en":
        return f"Hi {first_name}, how can I help you today?"

    return f"أهلاً يا {first_name}، أقدر أساعدك في إيه النهاردة؟"



@api_view(["POST"])
@permission_classes([IsAuthenticated])
def start_chat(request):
    customer = getattr(request.user, "customer", None)

    if customer is None:
        return Response(
            {"error": "No telecom customer is linked to this account."},
            status=status.HTTP_403_FORBIDDEN,
        )

    session_id = None

    try:
        with transaction.atomic():
            session = ChatSession.objects.create(
                user=request.user,
                status="waiting",
                handoff_requested=False,
            )
            session_id = session.id

            queue_result = reserve_chat_slot(session.id)

            session.status = queue_result["status"]
            session.save(update_fields=["status"])

    except Exception:
        logger.exception(
            "Failed to start chat session for user_id=%s.",
            request.user.pk,
        )

        # The DB transaction has rolled back before compensation starts.
        # Attempt cleanup even if the reservation call itself raised,
        # because Redis may have changed state before the error occurred.
        if session_id is not None:
            try:
                release_chat_slot(session_id)
            except Exception:
                logger.exception(
                    "Redis cleanup failed for chat session_id=%s.",
                    session_id,
                )

        return Response(
            {
                "error": (
                    "Chat service is temporarily unavailable. "
                    "Please try again."
                )
            },
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    greeting = None

    if session.status == "active":
        greeting = _welcome_text(customer)

        Message.objects.create(
            session=session,
            sender="ai",
            content=greeting,
        )

    return Response(
        {
            "status": session.status,
            "queue_position": queue_result["position"],
            "session_id": session.id,
            "greeting": greeting,
        },
        status=status.HTTP_200_OK,
    )


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def sessions(request):
    chats = ChatSession.objects.filter(
        user=request.user
    ).order_by("-started_at")

    serializer = ChatSessionSerializer(chats, many=True)
    return Response(serializer.data)


class SendMessageAPIView(APIView):
    permission_classes = [IsAuthenticated]

    HANDOFF_PHRASES = (
        "عايز اكلم موظف",
        "عايز أكلم موظف",
        "عايز اكلم خدمة العملاء",
        "عايز أكلم خدمة العملاء",
        "محتاج موظف",
        "حولني لموظف",
        "حوّلني لموظف",
        "عايز اكلم انسان",
        "عايز أكلم إنسان",
        "talk to a human",
        "talk to an agent",
        "speak to a representative",
        "human agent",
        "customer service agent",
    )

    @staticmethod
    def _handoff_requested(message):
        text = message.casefold().strip()

        return any(
            phrase.casefold() in text
            for phrase in SendMessageAPIView.HANDOFF_PHRASES
        )

    def post(self, request):
        serializer = SendMessageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        session = get_object_or_404(
            ChatSession,
            pk=serializer.validated_data["session_id"],
            user=request.user,
        )

        if session.status == "closed":
            return Response(
                {"error": "This conversation is closed."},
                status=status.HTTP_409_CONFLICT,
            )

        customer = getattr(request.user, "customer", None)

        if customer is None:
            return Response(
                {"error": "No telecom customer is linked to this account."},
                status=status.HTTP_403_FORBIDDEN,
            )

        message = serializer.validated_data["message"]

        Message.objects.create(
            session=session,
            sender="user",
            content=message,
        )

        # Handle explicit human handoff before checking the waiting status.
        if self._handoff_requested(message):
            try:
                result = HumanHandoffService.handoff(
                    session=session,
                    reason="Customer explicitly requested a human agent.",
                )
            except Exception:
                return Response(
                    {"error": "Unable to transfer the conversation right now."},
                    status=status.HTTP_503_SERVICE_UNAVAILABLE,
                )

            if not result.get("success"):
                return Response(
                    {"error": result.get("message", "Transfer failed.")},
                    status=status.HTTP_409_CONFLICT,
                )

            return Response({
                "response": result["message"],
                "handoff": True,
                "status": result["status"],
                "session_id": session.id,
            })

        # Distinguish AI-capacity waiting from the human-agent queue.
        if session.status == "waiting":
            if session.handoff_requested:
                response_text = (
                    "Your conversation is waiting for a human agent. "
                    "Please wait for an agent to join."
                )
                handoff = True
            else:
                response_text = (
                    "Your conversation is waiting for AI capacity. "
                    "Please wait while we prepare your session."
                )
                handoff = False

            return Response({
                "response": response_text,
                "handoff": handoff,
                "status": "waiting",
                "session_id": session.id,
            })

        # An assigned human agent owns this active conversation.
        if session.assigned_agent_id is not None:
            return Response({
                "response": (
                    "Your conversation is being handled by a human agent. "
                    "Please wait for their reply."
                ),
                "handoff": True,
                "status": session.status,
                "session_id": session.id,
            })

        try:
            result = AIEngineV2.process(
                session_id=session.id,
                phone_number=customer.phone_number,
                message=message,
            )
        except Exception:
            logger.exception(
                "AI engine failed for session_id=%s.", session.id
            )
            return Response(
                {"error": "AI service temporarily unavailable"},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        Message.objects.create(
            session=session,
            sender="ai",
            content=result["response"],
        )

        return Response(result)


class AgentQueueAPIView(APIView):
    """List conversations waiting for a human agent."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not is_agent(request.user):
            return Response(
                {"error": "Agent permissions required."},
                status=status.HTTP_403_FORBIDDEN,
            )

        waiting_sessions = (
            ChatSession.objects
            .filter(
                status="waiting",
                handoff_requested=True,
                assigned_agent__isnull=True,
            )
            .select_related("user", "assigned_agent")
            .order_by("started_at", "id")
        )

        return Response(
            ChatSessionSerializer(
                waiting_sessions,
                many=True,
            ).data
        )


class AgentMyChatsAPIView(APIView):
    """List active conversations assigned to the current agent."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not is_agent(request.user):
            return Response(
                {"error": "Agent permissions required."},
                status=status.HTTP_403_FORBIDDEN,
            )

        chats = (
            ChatSession.objects
            .filter(
                assigned_agent=request.user,
                status="active",
            )
            .select_related("user")
            .order_by("-started_at")
        )

        return Response(
            ChatSessionSerializer(chats, many=True).data
        )


class AgentClaimChatAPIView(APIView):
    """Atomically assign a human-agent waiting conversation."""

    permission_classes = [IsAuthenticated]

    def post(self, request, session_id):
        if not is_agent(request.user):
            return Response(
                {"error": "Agent permissions required."},
                status=status.HTTP_403_FORBIDDEN,
            )

        with transaction.atomic():
            session = get_object_or_404(
                ChatSession.objects.select_for_update(),
                pk=session_id,
            )

            if (
                session.status != "waiting"
                or not session.handoff_requested
                or session.assigned_agent_id is not None
            ):
                return Response(
                    {
                        "error": (
                            "This conversation is not waiting "
                            "for a human agent."
                        )
                    },
                    status=status.HTTP_409_CONFLICT,
                )

            session.assigned_agent = request.user
            session.status = "active"
            session.save(
                update_fields=["assigned_agent", "status"]
            )

            # Do not release an AI slot here. Handoff owns that operation.
            Message.objects.create(
                session=session,
                sender="system",
                content=(
                    "Conversation assigned to agent "
                    f"{request.user.username}."
                ),
            )

        return Response({
            "success": True,
            "session_id": session.id,
            "status": session.status,
            "assigned_agent": request.user.username,
        })


class AgentCloseChatAPIView(APIView):
    """Close a conversation assigned to the current agent."""

    permission_classes = [IsAuthenticated]

    def post(self, request, session_id):
        if not is_agent(request.user):
            return Response(
                {"error": "Agent permissions required."},
                status=status.HTTP_403_FORBIDDEN,
            )

        with transaction.atomic():
            session = get_object_or_404(
                ChatSession.objects.select_for_update(),
                pk=session_id,
                assigned_agent=request.user,
            )

            if session.status == "closed":
                return Response(
                    {"error": "This conversation is already closed."},
                    status=status.HTTP_409_CONFLICT,
                )

            session.status = "closed"
            session.ended_at = timezone.now()
            session.save(
                update_fields=["status", "ended_at"]
            )

            Message.objects.create(
                session=session,
                sender="system",
                content=(
                    "Conversation closed by agent "
                    f"{request.user.username}."
                ),
            )

        return Response({
            "success": True,
            "session_id": session.id,
            "status": "closed",
            "ended_at": session.ended_at,
        })


class AgentReplyAPIView(APIView):
    """Send a reply to a conversation assigned to the current agent."""

    permission_classes = [IsAuthenticated]

    def post(self, request, session_id):
        if not is_agent(request.user):
            return Response(
                {"error": "Agent permissions required."},
                status=status.HTTP_403_FORBIDDEN,
            )

        message = request.data.get("message")

        if not isinstance(message, str) or not message.strip():
            return Response(
                {"error": "A non-empty message is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        with transaction.atomic():
            session = get_object_or_404(
                ChatSession.objects.select_for_update(),
                pk=session_id,
                assigned_agent=request.user,
            )

            if session.status != "active":
                return Response(
                    {"error": "This conversation is not active."},
                    status=status.HTTP_409_CONFLICT,
                )

            saved_message = Message.objects.create(
                session=session,
                sender="agent",
                content=message.strip(),
            )

        return Response(
            {
                "success": True,
                "message": {
                    "id": saved_message.id,
                    "session_id": session.id,
                    "sender": saved_message.sender,
                    "content": saved_message.content,
                    "created_at": saved_message.created_at,
                },
            },
            status=status.HTTP_201_CREATED,
        )


class SessionMessagesAPIView(APIView):
    """
    Messages of one conversation, for polling.

    GET /api/chat/sessions/<id>/messages/?after=<last_message_id>
    Lets the customer UI (or the assigned agent) show new messages and see when a waiting
    chat becomes active. Internal system notices are not exposed.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request, session_id):
        session = get_object_or_404(ChatSession, pk=session_id)

        # The customer who owns the chat, or the agent assigned to it.
        is_owner = session.user_id == request.user.id
        is_assigned_agent = (
            is_agent(request.user)
            and session.assigned_agent_id == request.user.id
        )

        if not (is_owner or is_assigned_agent):
            return Response(
                {"error": "Not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        messages = (
            session.messages
            .exclude(sender="system")
            .order_by("id")
        )

        after = request.query_params.get("after")

        if after is not None:
            try:
                messages = messages.filter(id__gt=int(after))
            except ValueError:
                return Response(
                    {"error": "'after' must be a message id."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        return Response({
            "session_id": session.id,
            "status": session.status,
            "handoff": session.handoff_requested,
            "agent_assigned": session.assigned_agent_id is not None,
            "messages": MessageSerializer(messages, many=True).data,
        })


class AgentSessionMessagesAPIView(APIView):
    """Messages of a conversation that is waiting for / assigned to an agent."""

    permission_classes = [IsAuthenticated]

    def get(self, request, session_id):
        if not is_agent(request.user):
            return Response(
                {"error": "Agent permissions required."},
                status=status.HTTP_403_FORBIDDEN,
            )

        session = get_object_or_404(ChatSession, pk=session_id)

        # Agents may read a chat only while it is waiting for a human,
        # or when it is assigned to them.
        allowed = (
            session.handoff_requested and session.assigned_agent_id is None
        ) or session.assigned_agent_id == request.user.id

        if not allowed:
            return Response(
                {"error": "You cannot view this conversation."},
                status=status.HTTP_403_FORBIDDEN,
            )

        messages = session.messages.order_by("id")

        return Response({
            "session_id": session.id,
            "status": session.status,
            "customer": session.user.username,
            "messages": MessageSerializer(messages, many=True).data,
        })


class CustomerCloseChatAPIView(APIView):
    """Let the customer end their own conversation."""

    permission_classes = [IsAuthenticated]

    def post(self, request, session_id):
        with transaction.atomic():
            session = get_object_or_404(
                ChatSession.objects.select_for_update(),
                pk=session_id,
                user=request.user,
            )

            if session.status == "closed":
                return Response(
                    {"error": "This conversation is already closed."},
                    status=status.HTTP_409_CONFLICT,
                )

            session.status = "closed"
            session.ended_at = timezone.now()
            session.save(update_fields=["status", "ended_at"])

        # Free the AI slot (and promote the next waiting customer).
        try:
            release_chat_slot(session.id)
        except Exception:
            logger.exception(
                "Redis cleanup failed for closed session_id=%s.",
                session.id,
            )

        return Response({
            "success": True,
            "session_id": session.id,
            "status": "closed",
        })


@ensure_csrf_cookie
def chat_page(request):
    """Simple customer chat UI (served at /api/chat/)."""
    return render(request, "chat/chat.html")
