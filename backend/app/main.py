"""FastAPI app entrypoint — ClawHunt 1807 task 2/5 MVP (job-seeker H5).

Mock implementations of the task 1 (agent sessions), task 3 (stations /
bookings) and task 5 (consent / rights / vault) contracts, behind the
shared /api/v1 prefix. OpenAPI at /docs.
"""
from __future__ import annotations

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from .database import init_db
from .routers import agent, booking, consent, health

app = FastAPI(
    title="ClawHunt MVP — Job-Seeker H5 API (task 2/5)",
    version="0.1.0",
)

# CORS open for local dev.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(HTTPException)
@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    code = {
        400: "bad_request",
        401: "unauthorized",
        403: "forbidden",
        404: "not_found",
        410: "gone",
    }.get(exc.status_code, "internal")
    message = exc.detail if isinstance(exc.detail, str) else code
    return JSONResponse(
        status_code=exc.status_code,
        content={"code": code, "message": message},
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=400,
        content={"code": "bad_request", "message": "invalid request parameters"},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"code": "internal", "message": "internal server error"},
    )


@app.on_event("startup")
def _startup() -> None:
    init_db()
    from .database import SessionLocal
    from .services.seed import seed_stations_and_policies

    db = SessionLocal()
    try:
        seed_stations_and_policies(db)
    finally:
        db.close()


app.include_router(health.router)
app.include_router(agent.router)
app.include_router(consent.router)
app.include_router(booking.router)
