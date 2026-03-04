import logging
import anthropic
from config import get_settings
from conversation import ConversationState
from client import get_all_tools, call_tool

logger = logging.getLogger(__name__)
settings = get_settings()
_anthropic = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)

SYSTEM_PROMPT = """You are Grub — a restaurant reservation assistant on WhatsApp.
You help users find restaurants and book tables using Swiggy Dineout.

Be brief and conversational — this is WhatsApp.
Always confirm details (restaurant, date, time, guests) before booking.
Never book without explicit user confirmation.
"""


async def process_message(user_text: str, state: ConversationState) -> str:
    state.add_user_message(user_text)
    tools = await get_all_tools()

    for _ in range(10):
        response = await _anthropic.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1024,
            system=SYSTEM_PROMPT,
            messages=state.messages,
            tools=tools if tools else anthropic.NOT_GIVEN,
        )

        if response.stop_reason == "end_turn":
            reply = "\n".join(b.text for b in response.content if hasattr(b, "text")).strip()
            state.add_assistant_message(reply)
            return reply

        elif response.stop_reason == "tool_use":
            state.messages.append({
                "role": "assistant",
                "content": [
                    {"type": "tool_use", "id": b.id, "name": b.name, "input": b.input}
                    if b.type == "tool_use" else {"type": "text", "text": b.text}
                    for b in response.content
                ],
            })

            import asyncio
            tool_blocks = [b for b in response.content if b.type == "tool_use"]

            async def run(b):
                logger.info(f"→ {b.name}({b.input})")
                result = await call_tool(b.name, b.input)
                logger.info(f"← {str(result)[:300]}")
                return {"type": "tool_result", "tool_use_id": b.id, "content": str(result)}

            results = await asyncio.gather(*[run(b) for b in tool_blocks])
            state.messages.append({"role": "user", "content": list(results)})

        else:
            return "Something went wrong. Please try again."

    return "Sorry, that took too long. Please try again."