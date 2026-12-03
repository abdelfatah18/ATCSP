from chat.models import Message


class MemoryManager:
    @staticmethod
    def load(session, limit=20, current_message=None):
        """
        Return the recent conversation as [{"role", "content"}, ...].
        System notices (queue / handoff events) are not part of the
        dialogue the model should see.
        """
        messages = list(
            Message.objects.filter(session=session)
            .exclude(sender="system")
            .order_by("-created_at", "-id")[:limit]
        )

        messages.reverse()

        history = [
            {
                "role": message.sender,
                "content": message.content,
            }
            for message in messages
        ]

        # The API saves the current user message before calling the engine.
        # Remove that latest copy because the engine adds it separately.
        if (
            current_message is not None
            and history
            and history[-1]["role"] == "user"
            and history[-1]["content"] == current_message
        ):
            history.pop()

        return history
