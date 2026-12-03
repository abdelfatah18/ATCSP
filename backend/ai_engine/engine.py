from chat.models import ChatSession

from conversation.context_builder import ContextBuilder
from conversation.intent_classifier import classify_intent

from crm.services.context_service import ContextService

from ai_engine.functions.tool_definitions import TOOLS
from ai_engine.agent.agent import Agent
from ai_engine.runtime.response_builder import ResponseBuilder

from ai_engine.memory.memory import MemoryManager
from ai_engine.planner.planner import Planner
from ai_engine.tools.tool_selector import ToolSelector
from ai_engine.tools.tool_executor import ToolExecutor
from ai_engine.prompt_builder import PromptBuilder


class AIEngine:

    @staticmethod
    def process(
        session_id,
        phone_number,
        user_message
    ):

        # ============================
        # 1- Detect Intent
        # ============================

       

        # ============================
        # 2- Load Chat Session
        # ============================

        session = ChatSession.objects.get(
            id=session_id
        )

        # ============================
        # 3- Conversation Context
        # ============================

        conversation_context = ContextBuilder.build(
            session
        )

        # ============================
        # 4- Customer Context
        # ============================

        customer_context = ContextService.build(
            phone_number
        )

        print("=" * 50)
        print("PHONE :", phone_number)
        print("CUSTOMER CONTEXT :", customer_context)
        print("=" * 50)

        # ============================
        # 5- Memory
        # ============================

        history = MemoryManager.get_history(
            session_id
        )

        # ============================
        # 6- Plan
        # ============================

        

        # ============================
        # 7- Select Tool
        # ============================

    

       
        # ============================
        # 8- Execute Tool
        # ============================

        tool_result = None

        

        print("TOOL RESULT :", tool_result)

        # ============================
        # 9- Build Prompt
        # ============================

        prompt = PromptBuilder.build(

            context=customer_context,

            history=history,

            message=user_message,

            tool_result=tool_result

        )

        # ============================
        # 10- Ask Gemini
        # ============================

        raw_response = Agent.think(

            prompt,

            TOOLS,

        )
        print("=" * 50)
        print(raw_response)
        print("=" * 50)

        print(raw_response.candidates[0].content.parts)
        response = ResponseBuilder.build(
            raw_response
        )

        # ============================
        # 12- Return
        # ============================

        result = {

            

            "tool_result": tool_result,

            "response": response

            }

        print(result)
        print(type(result["response"]))

        return result