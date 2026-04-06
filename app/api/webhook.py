from fastapi import APIRouter, HTTPException, Query, Request
from app.core.config import settings
from app.db.session import SessionLocal
from app.services.rule_engine import process_webhook_payload
from app.utils.logger import get_logger

router = APIRouter()
logger = get_logger(__name__)


@router.get("/webhook")
def verify_webhook(
    hub_mode: str | None = Query(default=None, alias="hub.mode"),
    hub_verify_token: str | None = Query(default=None, alias="hub.verify_token"),
    hub_challenge: str | None = Query(default=None, alias="hub.challenge"),
):
    logger.info(
        "Webhook verify request mode=%s verify_token=%s",
        hub_mode,
        hub_verify_token,
    )

    if hub_mode == "subscribe" and hub_verify_token == settings.WEBHOOK_VERIFY_TOKEN:
        try:
            return int(hub_challenge) if hub_challenge is not None else 0
        except ValueError:
            return hub_challenge or ""

    raise HTTPException(status_code=403, detail="verify token mismatch")


@router.post("/webhook")
async def receive_webhook(request: Request):
    payload = await request.json()
    logger.info("Received webhook payload: %s", payload)

    db = SessionLocal()
    try:
        results = await process_webhook_payload(payload, db)
        return {"status": "ok", "results": results}
    finally:
        db.close()