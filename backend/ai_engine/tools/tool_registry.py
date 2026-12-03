from ai_engine.tools.get_balance import GetBalanceTool
from ai_engine.tools.get_remaining_data import GetRemainingDataTool
from ai_engine.tools.get_remaining_minutes import GetRemainingMinutesTool
from ai_engine.tools.renew_package import RenewPackageTool
from ai_engine.tools.check_network_status import CheckNetworkStatusTool
from ai_engine.tools.create_complaint import CreateComplaintTool
from ai_engine.tools.search_knowledge import SearchKnowledgeTool
from ai_engine.tools.list_packages import ListPackagesTool


class ToolRegistry:

    TOOLS = {

        "get_balance": GetBalanceTool.execute,

        "get_remaining_data": GetRemainingDataTool.execute,

        "get_remaining_minutes": GetRemainingMinutesTool.execute,

        "renew_package": RenewPackageTool.execute,

        "check_network_status": CheckNetworkStatusTool.execute,

        "create_complaint": CreateComplaintTool.execute,

        "search_knowledge": SearchKnowledgeTool.execute,

        "list_packages": ListPackagesTool.execute,

    }

    @classmethod
    def get_tool(cls, name):
        return cls.TOOLS.get(name)