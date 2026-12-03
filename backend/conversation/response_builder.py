def build_response(

    intent,

    context,

    message

):

    return {

        "intent": intent,

        "message": message,

        "history_count": context.count()

    }