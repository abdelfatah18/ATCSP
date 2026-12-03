from knowledge.services import KnowledgeService


class SearchKnowledgeTool:

    @staticmethod
    def execute(context, query):
        customer = context.get("customer")

        articles = KnowledgeService.search(
            query,
            language=getattr(customer, "language", None),
        )

        if not articles:
            return {
                "success": True,
                "found": False,
                "message": "No matching knowledge-base article.",
            }

        return {
            "success": True,
            "found": True,
            "articles": articles,
        }
