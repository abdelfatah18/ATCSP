import os

from google import genai
from google.genai import types


class GeminiProviderV2:
    def __init__(self):
        self._client = None
        self.model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

    @property
    def client(self):
        # Created on first use so importing the app never needs the key.
        if self._client is None:
            self._client = genai.Client(
                api_key=os.getenv("GEMINI_API_KEY")
            )
        return self._client

    def generate(self, contents, tools=None, system_instruction=None):
        config = types.GenerateContentConfig(
            system_instruction=system_instruction,
            tools=tools or [],
            temperature=0.4,
            automatic_function_calling=(
                types.AutomaticFunctionCallingConfig(
                    disable=True
                )
            ),
        )

        return self.client.models.generate_content(
            model=self.model,
            contents=contents,
            config=config,
        )
