from chat.models import Message


class ContextBuilder:

    @staticmethod
    def build(session):

        return (
            Message.objects
            .filter(session=session)
            .order_by("created_at")
        )