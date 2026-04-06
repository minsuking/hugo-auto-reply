import asyncio
import httpx
from app.core.config import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)


class InstagramAPIError(Exception):
    pass


def _build_graph_url(path: str) -> str:
    path = path.lstrip("/")
    return f"https://graph.facebook.com/{settings.GRAPH_API_VERSION}/{path}"


async def _post_with_retry(url: str, json_data: dict, retries: int = 2) -> dict:
    last_error = None

    for attempt in range(retries + 1):
        try:
            async with httpx.AsyncClient(timeout=20) as client:
                resp = await client.post(url, json=json_data)
                logger.info("Instagram POST %s -> %s", url, resp.status_code)

                if 200 <= resp.status_code < 300:
                    return resp.json()

                text = resp.text
                logger.error("Instagram API error response: %s", text)

                if resp.status_code < 500:
                    raise InstagramAPIError(f"API error {resp.status_code}: {text}")

                last_error = InstagramAPIError(f"Server error {resp.status_code}: {text}")

        except Exception as exc:
            last_error = exc
            logger.exception("POST retryable failure attempt=%s", attempt + 1)

        if attempt < retries:
            await asyncio.sleep(1.5 * (attempt + 1))

    raise InstagramAPIError(str(last_error))


async def send_private_reply(comment_id: str, message: str) -> dict:
    url = _build_graph_url(f"{comment_id}/private_replies")
    payload = {
        "message": message,
        "access_token": settings.INSTAGRAM_ACCESS_TOKEN,
    }
    return await _post_with_retry(url, payload)


async def reply_to_comment(comment_id: str, message: str) -> dict:
    url = _build_graph_url(f"{comment_id}/replies")
    payload = {
        "message": message,
        "access_token": settings.INSTAGRAM_ACCESS_TOKEN,
    }
    return await _post_with_retry(url, payload)