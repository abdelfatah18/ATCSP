class GetBalanceTool:

    @staticmethod
    def execute(context):

        subscription = context["subscription"]

        return {
            "balance": float(subscription.balance)
        }