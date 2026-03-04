import logging
from fastapi import APIRouter, Request, Response
from twilio.request_validator import RequestValidator
from twilio.twiml.messaging_response import MessagingResponse

from config import get_settings
from conversation import conversation_store
from agent import process_message

logger = logging.getLogger(__name__)
settings = get_settings()
router = APIRouter()
_validator = RequestValidator(settings.twilio_auth_token)


def _twiml(text: str) -> Response:
    resp = MessagingResponse()
    resp.message(text)
    return Response(content=str(resp), media_type="application/xml")


@router.post("/webhook")
async def whatsapp_webhook(request: Request):
    form = dict(await request.form())
    logger.info(f"Incoming webhook: {form}")  # Log everything so we can debug

    phone     = form.get("From", "")
    body      = form.get("Body", "").strip()
    num_media = int(form.get("NumMedia", 0))

    if num_media > 0:
        return _twiml("I can only process text messages right now 😊")

    if not body:
        return _twiml("I didn't catch that. What would you like to order?")

    if body.lower() in {"reset", "start over", "cancel", "new order"}:
        conversation_store.clear(phone)
        return _twiml("🔄 Reset! What would you like to order?")

    state = conversation_store.get_or_create(phone)
    try:
        reply = await process_message(body, state)
    except Exception as e:
        logger.exception(f"Agent error: {e}")
        reply = "😅 Something went wrong. Try again or send 'reset'."

    return _twiml(reply)



@router.get("/health")
async def health():
    return {"status": "ok"}