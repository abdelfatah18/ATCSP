def get_balance(context):

    subscription = context.get("subscription")

    if subscription is None:

        return None

    return {

        "balance": float(subscription.balance)

    }


def get_remaining_data(context):

    subscription = context.get("subscription")

    if subscription is None:

        return None

    return {

        "remaining_data": subscription.remaining_data

    }


def get_remaining_minutes(context):

    subscription = context.get("subscription")

    if subscription is None:

        return None

    return {

        "remaining_minutes": subscription.remaining_minutes

    }