from google.genai import types

from ai_engine.functions.tool_definitions import TOOLS


def build_gemini_tools():

    declarations = []

    for tool in TOOLS:

        declarations.append(

            types.FunctionDeclaration(

                name=tool["name"],

                description=tool["description"],

                parameters={

                    "type": "OBJECT",

                    "properties": {}

                }

            )

        )

    return [

        types.Tool(

            function_declarations=declarations

        )

    ]