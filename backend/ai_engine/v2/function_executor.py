import logging

from ai_engine.tools.tool_executor import ToolExecutor

logger = logging.getLogger(__name__)


class FunctionExecutor:

    @staticmethod
    def execute(function_call, context):
        tool_name = function_call.name
        args = dict(function_call.args or {})

        try:
            return ToolExecutor.execute(
                tool_name,
                context=context,
                **args
            )
        except Exception:
            # A bad argument list or a tool bug must not crash the chat.
            logger.exception("Tool %s failed.", tool_name)

            return {
                "success": False,
                "error": f"Tool '{tool_name}' failed to run.",
            }
