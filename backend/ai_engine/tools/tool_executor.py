from ai_engine.tools.tool_registry import ToolRegistry


class ToolExecutor:

    @staticmethod
    def execute(

        tool_name,

        **kwargs

    ):

        tool = ToolRegistry.get_tool(
            tool_name
        )

        if tool is None:

            return None

        return tool(**kwargs)