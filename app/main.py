import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.core.logging_config import configure_logging
from app.core.scheduler import OrderScheduler
from app.database import Base, engine
from app.routes.orders import router as orders_router

configure_logging()
logger = logging.getLogger(__name__)
scheduler = OrderScheduler()


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    scheduler.start()
    logger.info("Application startup complete")
    try:
        yield
    finally:
        scheduler.shutdown()
        logger.info("Application shutdown complete")


app = FastAPI(
    title="Order Processing System",
    description="FastAPI order processing service with state lifecycle rules.",
    version="1.0.0",
    lifespan=lifespan,
)
app.include_router(orders_router)


@app.exception_handler(Exception)
async def unhandled_exception_handler(_: Request, exc: Exception):
    logger.exception("Unhandled server error: %s", exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"},
    )
