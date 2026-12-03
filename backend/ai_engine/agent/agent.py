from ai_engine.services.llm_service import LLMService


class Agent:

    @staticmethod
    def think(

        prompt,

        tools,

    ):

        return LLMService.generate(

            prompt=prompt,

            tools=tools,

        )