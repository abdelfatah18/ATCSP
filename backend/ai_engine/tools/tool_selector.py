class ToolSelector:

    TOOL_MAP = {

        "CHECK_BALANCE": "get_balance",

        "RENEW_PACKAGE": "renew_package",

        "CREATE_COMPLAINT": "create_complaint",

        "CHECK_NETWORK": "check_network_status",

    }

    @staticmethod
    def select(intent):

        return ToolSelector.TOOL_MAP.get(intent)