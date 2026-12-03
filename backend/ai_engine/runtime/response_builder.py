class ResponseBuilder:

    @staticmethod
    def build(response):

        if response is None:
            return ""

        try:
            return response.text
        except Exception:
            return ""