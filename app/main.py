import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, select

from app.api.events import router as events_router
from app.collect import collect
from app.db import SessionLocal, init_db
from app.models import Event

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")

app = FastAPI(title="rmg", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(events_router)


@app.on_event("startup")
def on_startup() -> None:
    init_db()
    session = SessionLocal()
    try:
        count = session.scalar(select(func.count()).select_from(Event)) or 0
    finally:
        session.close()
    if count == 0:
        try:
            collect(source="auto")
        except Exception:
            logging.getLogger(__name__).exception("Startup collect failed")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "rmg"}
