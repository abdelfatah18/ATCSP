from .intent_classifier import classify_intent
from .context_builder import build_context
from .response_builder import build_response


class ConversationPipeline:

    @staticmethod
    def process(

        session,

        message

    ):

        intent = classify_intent(

            message
        )

        context = build_context(

            session
        )

        response = build_response(

            intent,

            context,

            message
        )

        return response