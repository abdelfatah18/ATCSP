import json
import logging

from google.genai import types

from chat.models import ChatSession
from crm.services.context_service import ContextService
from knowledge.services import KnowledgeService
from queue_manager.handoff_service import HumanHandoffService

from ai_engine.prompt_builder import PromptBuilder
from ai_engine.v2.gemini_provider import GeminiProviderV2
from ai_engine.runtime.response_builder import ResponseBuilder
from ai_engine.functions.tool_definitions import TOOLS
from ai_engine.v2.function_executor import FunctionExecutor
from ai_engine.memory.memory_manager import MemoryManager

logger = logging.getLogger(__name__)


# Fixed texts for the few situations where the wording must not vary.
MESSAGES = {
    "ar": {
        "no_customer": "لم نتمكن من العثور على بيانات العميل المرتبطة بالرقم ده.",
        "no_reply": "معلش حصلت مشكلة عندنا ومقدرتش أرد دلوقتي، ممكن تعيد رسالتك؟",
        "tool_limit": (
            "الطلب محتاج خطوات أكتر من المسموح. ممكن تعيد طلبك، "
            "أو أحوّلك لموظف خدمة عملاء؟"
        ),
        "renew_mixed": "ممكن نجدد الباقة لوحدها من غير طلبات تانية معاها؟",
        "handoff_ok": (
            "تمام يا {name}، حوّلت محادثتك لموظف خدمة عملاء، "
            "وهيرد عليك هنا في نفس المحادثة في أقرب وقت."
        ),
        "handoff_fail": "معلش مقدرتش أحوّل المحادثة دلوقتي، جرّب تاني بعد شوية.",
        "renewed": (
            "تم تجديد باقة {package} بنجاح ✅\n"
            "التكلفة: {price_charged}\n"
            "رصيدك دلوقتي: {remaining_balance}\n"
            "البيانات المتاحة: {remaining_data}\n"
            "الدقايق المتاحة: {remaining_minutes}\n"
            "موعد التجديد الجاي: {renewal_date}"
        ),
    },
    "en": {
        "no_customer": "We couldn't find customer data for this phone number.",
        "no_reply": "Sorry, something went wrong and I couldn't reply. Could you send that again?",
        "tool_limit": (
            "That request needs more steps than I can run at once. "
            "Could you try again, or would you like a human agent?"
        ),
        "renew_mixed": "Could we renew the package on its own, without other requests?",
        "handoff_ok": (
            "Sure {name}, I've transferred you to a customer service agent. "
            "They'll reply here in this chat shortly."
        ),
        "handoff_fail": "Sorry, I couldn't transfer the chat right now. Please try again shortly.",
        "renewed": (
            "Your {package} package has been renewed ✅\n"
            "Charged: {price_charged}\n"
            "Remaining balance: {remaining_balance}\n"
            "Data available: {remaining_data}\n"
            "Minutes available: {remaining_minutes}\n"
            "Next renewal: {renewal_date}"
        ),
    },
}


def _text(language, key, **values):
    table = MESSAGES.get(language) or MESSAGES["ar"]
    return table[key].format(**values) if values else table[key]


class AIEngineV2:
    provider = GeminiProviderV2()
    MAX_TOOL_ROUNDS = 5

    @staticmethod
    def _make_json_safe(value):
        """Convert tool output into JSON-compatible data."""
        return json.loads(json.dumps(value, default=str))

    @staticmethod
    def _build_contents(history, message):
        """Conversation history as real alternating turns for the model."""
        contents = []

        for item in history:
            role = "user" if item["role"] == "user" else "model"
            contents.append(
                types.Content(
                    role=role,
                    parts=[types.Part.from_text(text=item["content"])],
                )
            )

        contents.append(
            types.Content(
                role="user",
                parts=[types.Part.from_text(text=message)],
            )
        )

        return contents

    @classmethod
    def process(cls, session_id, phone_number, message):
        session = ChatSession.objects.get(id=session_id)
        context = ContextService.build(phone_number)

        if context is None:
            return {"response": _text("ar", "no_customer")}

        customer = context["customer"]
        language = customer.language or "ar"
        first_name = (customer.full_name or "").split(" ")[0]

        history = MemoryManager.load(session, current_message=message)

        try:
            knowledge = KnowledgeService.search(message, language=language)
        except Exception:
            logger.exception("Knowledge search failed.")
            knowledge = []

        system_instruction = PromptBuilder.build_system_instruction(
            context,
            knowledge,
        )

        contents = cls._build_contents(history, message)

        for tool_round in range(cls.MAX_TOOL_ROUNDS + 1):
            response = cls.provider.generate(
                contents,
                TOOLS,
                system_instruction=system_instruction,
            )

            candidate = next(
                (
                    item
                    for item in (response.candidates or [])
                    if getattr(item, "content", None) is not None
                ),
                None,
            )

            if candidate is None:
                return {"response": _text(language, "no_reply")}

            model_content = candidate.content
            function_calls = [
                part.function_call
                for part in (model_content.parts or [])
                if getattr(part, "function_call", None) is not None
            ]

            if not function_calls:
                text = ResponseBuilder.build(response).strip()

                return {
                    "response": text or _text(language, "no_reply")
                }

            # A further tool round is rejected before executing any tool.
            if tool_round >= cls.MAX_TOOL_ROUNDS:
                return {"response": _text(language, "tool_limit")}

            # Transfer to a human agent ends the AI's turn.
            handoff_call = next(
                (c for c in function_calls if c.name == "request_human_agent"),
                None,
            )

            if handoff_call is not None:
                return cls._handoff(
                    session,
                    handoff_call,
                    language,
                    first_name,
                )

            # A package renewal changes customer state. Avoid executing
            # a batch that mixes this operation with other tool calls.
            if len(function_calls) > 1 and any(
                call.name == "renew_package" for call in function_calls
            ):
                return {"response": _text(language, "renew_mixed")}

            contents.append(model_content)
            function_response_parts = []

            for function_call in function_calls:
                tool_result = FunctionExecutor.execute(
                    function_call,
                    context,
                )

                if (
                    function_call.name == "renew_package"
                    and isinstance(tool_result, dict)
                    and tool_result.get("success") is True
                ):
                    # Money moved: the wording is fixed so figures are exact.
                    return {
                        "response": _text(
                            language,
                            "renewed",
                            **{
                                key: tool_result.get(key, "-")
                                for key in (
                                    "package",
                                    "price_charged",
                                    "remaining_balance",
                                    "remaining_data",
                                    "remaining_minutes",
                                    "renewal_date",
                                )
                            },
                        )
                    }

                if tool_result is None:
                    tool_result = {
                        "success": False,
                        "error": (
                            f"Tool '{function_call.name}' "
                            "was not found or returned no result."
                        ),
                    }

                function_response_parts.append(
                    types.Part.from_function_response(
                        name=function_call.name,
                        response={
                            "result": cls._make_json_safe(tool_result)
                        },
                    )
                )

            contents.append(
                types.Content(
                    role="user",
                    parts=function_response_parts,
                )
            )

        return {"response": _text(language, "tool_limit")}

    @staticmethod
    def _handoff(session, function_call, language, first_name):
        args = dict(function_call.args or {})
        reason = str(args.get("reason") or "AI requested a human agent.")

        try:
            result = HumanHandoffService.handoff(
                session=session,
                reason=reason[:500],
            )
        except Exception:
            logger.exception(
                "AI handoff failed for session %s.", session.id
            )
            result = {"success": False}

        if not result.get("success"):
            return {"response": _text(language, "handoff_fail")}

        return {
            "response": _text(language, "handoff_ok", name=first_name),
            "handoff": True,
            "status": result.get("status", "waiting"),
        }
