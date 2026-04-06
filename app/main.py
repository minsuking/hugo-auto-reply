from fastapi import FastAPI
from app.api.webhook import router as webhook_router
from app.db.crud import seed_default_rules
from app.db.session import Base, SessionLocal, engine
from app.utils.logger import get_logger

logger = get_logger(__name__)

app = FastAPI(title="Instagram Auto Reply", version="1.0.0")
app.include_router(webhook_router)


@app.on_event("startup")
def on_startup():
    logger.info("Creating database tables...")
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        seed_default_rules(db)
        logger.info("Default rules seeded if needed.")
    finally:
        db.close()


@app.get("/health")
def health():
    return {"status": "ok"}