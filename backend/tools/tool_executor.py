from .registry import TOOLS


class ToolExecutor:

    @staticmethod
    def execute(

        tool_name,

        *args,

        **kwargs

    ):

        tool = TOOLS.get(tool_name)

        if not tool:

            raise Exception(

                "Tool Not Found"

            )

        return tool(

            *args,

            **kwargs

        )