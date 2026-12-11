import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.routers import auth, meetings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("MeetingMind AI backend starting...")
    yield
    logger.info("MeetingMind AI backend shutting down...")


app = FastAPI(
    title="MeetingMind AI",
    description="AI-powered meeting assistant API",
    version="1.0.0",
    lifespan=lifespan,
)

origins = [origin.strip() for origin in settings.CORS_ORIGINS.split(",")]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api")
app.include_router(meetings.router, prefix="/api")


@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "meetingmind-ai"}
