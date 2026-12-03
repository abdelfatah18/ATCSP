from ai_engine.tools.tool_executor import ToolExecutor


class AgentRuntime:

    @staticmethod
    def execute(

        function_call,

        context,

    ):

        return ToolExecutor.execute(

            function_call.name,

            context=context,

            **function_call.arguments,

        )