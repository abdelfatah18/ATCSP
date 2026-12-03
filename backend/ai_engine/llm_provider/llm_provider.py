from .gemini_provider import GeminiProvider


class LLMProvider:

    provider = GeminiProvider()

    @classmethod
    def generate(

        cls,

        prompt,

        tools=None,

    ):

        return cls.provider.generate(

            prompt,

            tools,

        )