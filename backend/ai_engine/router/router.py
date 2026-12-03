class AIRouter:

    @staticmethod
    def should_use_tool(intent):

        tool_intents = [

            "CHECK_BALANCE",

            "RENEW_PACKAGE",

            "CREATE_COMPLAINT",

            "CHECK_NETWORK"

        ]

        return intent in tool_intents