from fastapi import FastAPI
from app.routers.display import router as display_router
from app.routers.display_osd import router as display_osd_router


import logging
import time
import traceback

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.core.config import settings


logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.DEBUG),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)

logger = logging.getLogger("display_api")


app = FastAPI(title='Display List Migration', version='1.0.0')
app.include_router(display_router)
app.include_router(display_osd_router)
