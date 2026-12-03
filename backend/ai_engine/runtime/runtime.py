from ai_engine.tools.tool_executor import ToolExecutor


class AgentRuntime:

    @staticmethod
    def execute(

        tool_name,

        context,

        arguments=None,

    ):

        if arguments is None:

            arguments = {}

        return ToolExecutor.execute(

            tool_name,

            context=context,

            **arguments,

        )