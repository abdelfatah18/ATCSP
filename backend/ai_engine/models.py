from chat.models import ChatSession
from chat.models import Message


class MemoryManager:

    @staticmethod
    def get_history(session_id):

        session = ChatSession.objects.get(
            id=session_id
        )

        messages = Message.objects.filter(
            session=session
        ).order_by("created_at")

        history = []

        for message in messages:

            history.append({

                "role": message.sender,

                "content": message.content

            })

        return history