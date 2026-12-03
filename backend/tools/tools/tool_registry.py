class ToolRegistry:

    _tools = {}

    @classmethod
    def register(
        cls,
        name,
        tool
    ):

        cls._tools[name] = tool

    @classmethod
    def get_tool(
        cls,
        name
    ):

        return cls._tools.get(name)

    @classmethod
    def all_tools(cls):

        return cls._tools