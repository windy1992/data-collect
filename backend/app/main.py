import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import crawlers, meta, parsers, pipelines, sinkers, tasks
from app.config import settings
from app.core import mq
from app.db.database import init_db
from app.scheduler import scheduler as sched

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    await mq.declare_queues()
    sched.start_scheduler()
    yield
    sched.shutdown_scheduler()
    await mq.close_connection()


app = FastAPI(title=settings.app_name, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for r in (crawlers, parsers, sinkers, pipelines, tasks, meta):
    app.include_router(r.router, prefix=settings.api_prefix)


@app.get("/health")
def health():
    return {"status": "ok"}
