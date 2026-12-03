from ai_engine.tools.tool_registry import ToolRegistry


class FunctionExecutor:

    @staticmethod
    def execute(function_call, context):

        tool = ToolRegistry.get_tool(
            function_call.name
        )

        if tool is None:
            return None

        arguments = {}

        if hasattr(function_call, "args"):
            arguments = function_call.args

        return tool(
            context=context,
            **arguments
        )