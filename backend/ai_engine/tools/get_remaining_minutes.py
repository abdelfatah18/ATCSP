class GetRemainingMinutesTool:

    @staticmethod
    def execute(context):

        subscription = context.get("subscription")

        if not subscription:
            return {
                "remaining_minutes": 0
            }

        return {
            "remaining_minutes": subscription.remaining_minutes
        }