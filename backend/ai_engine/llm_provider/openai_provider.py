
from .base import BaseLLM


class OpenAIProvider(BaseLLM):

    def generate(self, prompt):

        return "OpenAI Response"