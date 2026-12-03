class Planner:

    @staticmethod
    def create_plan(intent):

        plans = {

            "CHECK_BALANCE": [
                "load_customer",
                "get_balance"
            ],

            "RENEW_PACKAGE": [
                "load_customer",
                "load_subscription",
                "renew_package"
            ],

            "CREATE_COMPLAINT": [
                "load_customer",
                "create_ticket"
            ],

            "GENERAL": [
                "knowledge_search"
            ]

        }

        return plans.get(
            intent,
            plans["GENERAL"]
        )