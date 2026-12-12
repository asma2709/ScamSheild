"""ScamShield AI - FastAPI entry point.

Run from the backend folder:  uvicorn main:app --reload --port 8000
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pymongo.errors import PyMongoError

from app.config import get_settings
from app.database.mongodb import DatabaseNotConfiguredError, close_connection, init_database
from app.routes.adaption import router as adaption_router
from app.routes.analyze import router as analyze_router
from app.routes.auth import router as auth_router
from app.routes.health import router as health_router
from app.routes.history import router as history_router
from app.routes.opportunities import router as opportunities_router
from app.routes.profile import router as profile_router
from app.routes.records import analyses_router, documents_router, reports_router
from app.services.exceptions import ServiceError
from app.services.ml_service import ml_manager

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    ml_manager.load()  # load ML model once at startup
    init_database()  # never raises: logs the status, creates missing collections/indexes when Atlas is reachable
    yield
    close_connection()


app = FastAPI(title=settings.app_name, version=settings.app_version,
              description="Student Opportunity Safety Platform API", lifespan=lifespan)

app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_credentials=True,
                   allow_methods=["*"], allow_headers=["*"])

app.include_router(health_router)
app.include_router(auth_router)
app.include_router(opportunities_router)
app.include_router(analyze_router)
app.include_router(history_router)
app.include_router(profile_router)
app.include_router(analyses_router)
app.include_router(reports_router)
app.include_router(documents_router)
app.include_router(adaption_router)


@app.exception_handler(RequestValidationError)
async def validation_error_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
    """Same 422 shape as FastAPI's default, but without echoing the submitted values (e.g. passwords)."""
    errors = [{"type": e.get("type"), "loc": e.get("loc"), "msg": e.get("msg")} for e in exc.errors()]
    return JSONResponse(status_code=422, content={"detail": errors})


@app.exception_handler(ServiceError)
async def service_error_handler(_: Request, exc: ServiceError) -> JSONResponse:
    """Expected service-layer errors (invalid ID, not found, duplicate) become clean JSON responses."""
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})


@app.exception_handler(DatabaseNotConfiguredError)
async def db_not_configured_handler(_: Request, __: DatabaseNotConfiguredError) -> JSONResponse:
    return JSONResponse(status_code=503, content={"detail": "The database is not configured on the server."})


@app.exception_handler(PyMongoError)
async def db_error_handler(_: Request, exc: PyMongoError) -> JSONResponse:
    logging.getLogger("scamshield.database").error("Database error: %s", type(exc).__name__)
    return JSONResponse(status_code=503, content={"detail": "The database is temporarily unavailable. Please try again."})
