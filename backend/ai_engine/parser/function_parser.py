from ai_engine.llm_provider.llm_provider import LLMProvider


class LLMService:

    @staticmethod
    def generate(

        prompt,

        tools=None,

    ):

        return LLMProvider.generate(

            prompt=prompt,

            tools=tools,

        )