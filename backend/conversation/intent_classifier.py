def classify_intent(message):

    message = message.lower()

    if "رصيد" in message:

        return "CHECK_BALANCE"

    if "باقة" in message:

        return "RENEW_PACKAGE"

    if "شكوى" in message:

        return "CREATE_COMPLAINT"

    return "GENERAL"