from ai_engine.tools.tool_registry import ToolRegistry


class ToolSchema:

    @staticmethod
    def all():

        return ToolRegistry.list_tools()    