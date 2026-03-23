import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    APP_ENV: str = os.getenv("APP_ENV", "dev")
    PORT: int = int(os.getenv("PORT", "8000"))

    META_VERIFY_TOKEN: str = os.getenv("META_VERIFY_TOKEN", "")
    META_ACCESS_TOKEN: str = os.getenv("META_ACCESS_TOKEN", "")
    META_SEND_NODE_ID: str = os.getenv("META_SEND_NODE_ID", "")

    AUTO_REPLY_KEYWORDS = [
        x.strip().lower()
        for x in os.getenv("AUTO_REPLY_KEYWORDS", "문의,가격,링크,상담,신청,보내줘").split(",")
        if x.strip()
    ]
    AUTO_REPLY_MESSAGE: str = os.getenv(
        "AUTO_REPLY_MESSAGE",
        "댓글 감사합니다 :) 요청하신 내용 DM으로 안내드렸어요.",
    )

    SQLITE_PATH: str = os.getenv("SQLITE_PATH", "./data/app.db")


settings = Settings()