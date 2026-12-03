from google.genai import types


def _declare(name, description, properties=None, required=None):
    return types.FunctionDeclaration(
        name=name,
        description=description,
        parameters=types.Schema(
            type="OBJECT",
            properties=properties or {},
            required=required or None,
        ),
    )


TOOLS = [
    types.Tool(
        function_declarations=[
            _declare(
                "get_balance",
                "Get the customer's current balance.",
            ),
            _declare(
                "get_remaining_data",
                "Get the customer's remaining internet data.",
            ),
            _declare(
                "get_remaining_minutes",
                "Get the customer's remaining call minutes.",
            ),
            _declare(
                "list_packages",
                "List the active packages with price, data and minutes.",
            ),
            _declare(
                "renew_package",
                (
                    "Renew the customer's package and charge the balance. "
                    "First call it WITHOUT customer_confirmed to get the "
                    "price, tell the customer the price and ask them to "
                    "confirm. Call it again with customer_confirmed=true "
                    "ONLY after the customer's latest message clearly says "
                    "yes."
                ),
                properties={
                    "customer_confirmed": types.Schema(
                        type="BOOLEAN",
                        description=(
                            "True only if the customer explicitly "
                            "confirmed the renewal and its price."
                        ),
                    ),
                },
            ),
            _declare(
                "check_network_status",
                "Check the customer's network status.",
            ),
            _declare(
                "create_complaint",
                (
                    "Register a complaint for the customer. Gather a "
                    "short title and the details from the customer first."
                ),
                properties={
                    "title": types.Schema(type="STRING"),
                    "description": types.Schema(type="STRING"),
                },
                required=["title", "description"],
            ),
            _declare(
                "search_knowledge",
                (
                    "Search the company knowledge base (policies, how-to "
                    "steps, troubleshooting). Use it for any general "
                    "question about services before answering."
                ),
                properties={
                    "query": types.Schema(
                        type="STRING",
                        description="Short search phrase.",
                    ),
                },
                required=["query"],
            ),
            _declare(
                "request_human_agent",
                (
                    "Transfer the conversation to a human agent. Use when "
                    "the customer asks for a person, is clearly upset, or "
                    "you cannot solve the problem with your tools and the "
                    "knowledge base."
                ),
                properties={
                    "reason": types.Schema(
                        type="STRING",
                        description="Why the transfer is needed.",
                    ),
                },
                required=["reason"],
            ),
        ]
    )
]
