from crm.models import Subscription


class GetRemainingDataTool:

    @staticmethod
    def execute(context):

        subscription = context.get("subscription")

        if not subscription:
            return {
                "remaining_data": 0
            }

        return {
            "remaining_data": float(subscription.remaining_data)
        }