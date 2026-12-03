from django.test import SimpleTestCase

from ai_engine.tools.tool_registry import ToolRegistry
from ai_engine.tools.tool_executor import ToolExecutor


class ToolRegistryTests(SimpleTestCase):

    def test_registered_tools_exist(self):
        expected_tools = {
            "get_balance",
            "get_remaining_data",
            "get_remaining_minutes",
            "renew_package",
            "check_network_status",
            "create_complaint",
        }

        for tool_name in expected_tools:
            self.assertIsNotNone(
                ToolRegistry.get_tool(tool_name)
            )

    def test_unknown_tool_returns_none(self):
        result = ToolRegistry.get_tool(
            "unknown_tool"
        )

        self.assertIsNone(result)


class ToolExecutorTests(SimpleTestCase):

    def test_executor_runs_registered_tool(self):
        result = ToolExecutor.execute(
            "check_network_status",
            context={}
        )

        self.assertEqual(
            result,
            {
                "status": "Network is working normally."
            }
        )

    def test_executor_returns_none_for_unknown_tool(self):
        result = ToolExecutor.execute(
            "unknown_tool",
            context={}
        )

        self.assertIsNone(result)