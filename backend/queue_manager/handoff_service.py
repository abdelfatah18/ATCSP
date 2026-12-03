
import logging

from django.db import transaction

from chat.models import ChatSession, Message
from queue_manager.queue_service import release_chat_slot


logger = logging.getLogger(__name__)


def _release_chat_slot_after_commit(session_id):
    """
    Release the AI reservation after the database transaction commits.
    Log failures so they can be investigated and reconciled.
    """
    try:
        release_chat_slot(session_id)
    except Exception:
        logger.exception(
            "Failed to release AI capacity for handed-off session %s.",
            session_id,
        )


class HumanHandoffService:
    @staticmethod
    @transaction.atomic
    def handoff(session, reason):
        session = (
            ChatSession.objects
            .select_for_update()
            .get(pk=session.pk)
        )

        if session.status == "closed":
            return {
                "success": False,
                "message": "Cannot transfer a closed conversation.",
            }

        if session.assigned_agent_id is not None:
            return {
                "success": False,
                "message": (
                    "This conversation is already assigned to an agent."
                ),
            }

        # Retry the Redis release if a previous post-commit callback
        # failed. Do not create duplicate handoff messages.
        if session.handoff_requested:
            transaction.on_commit(
                lambda session_id=session.id: (
                    _release_chat_slot_after_commit(session_id)
                )
            )

            return {
                "success": True,
                "status": "waiting",
                "message": (
                    "Your conversation is already waiting for an agent."
                ),
            }

        session.handoff_requested = True
        session.assigned_agent = None
        session.status = "waiting"

        session.save(
            update_fields=[
                "status",
                "assigned_agent",
                "handoff_requested",
            ]
        )

        Message.objects.create(
            session=session,
            sender="system",
            content=f"HUMAN_HANDOFF: {reason}",
        )

        transaction.on_commit(
            lambda session_id=session.id: (
                _release_chat_slot_after_commit(session_id)
            )
        )

        return {
            "success": True,
            "status": "waiting",
            "message": (
                "Your conversation has been added to the agent queue."
            ),
        }