from ai_engine.llm_provider.llm_provider import LLMProvider


class ResponseGenerator:

    @staticmethod
    def generate(prompt):

        return LLMProvider.generate(prompt)