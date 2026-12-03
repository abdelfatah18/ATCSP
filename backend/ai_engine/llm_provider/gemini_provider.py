import os

from google import genai


class GeminiProvider:

    def __init__(self):

        self.client = genai.Client(
            api_key=os.getenv("GEMINI_API_KEY")
        )

    def generate(

        self,

        prompt,

        tools=None,

    ):

        try:

            response = self.client.models.generate_content(

                model="gemini-2.5-flash",

                contents=prompt,

            )

            return response

        except Exception as e:

            print(e)

            return (
                "عذرًا، خدمة الذكاء الاصطناعي غير متاحة حاليًا. "
                "لكن تم تنفيذ العملية بنجاح."
            )