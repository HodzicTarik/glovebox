from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.routers import auth, health, items, manual, mileage, n8n, services, vehicles

API_PREFIX = "/api"

app = FastAPI(
    title="Glovebox",
    docs_url=f"{API_PREFIX}/docs",
    openapi_url=f"{API_PREFIX}/openapi.json",
    redoc_url=None,
    # Not needed, and its default path is outside /api.
    swagger_ui_oauth2_redirect_url=None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router, prefix=API_PREFIX)
app.include_router(auth.router, prefix=API_PREFIX)
app.include_router(vehicles.router, prefix=API_PREFIX)
app.include_router(mileage.router, prefix=API_PREFIX)
app.include_router(items.router, prefix=API_PREFIX)
app.include_router(services.router, prefix=API_PREFIX)
app.include_router(manual.router, prefix=API_PREFIX)
app.include_router(n8n.router, prefix=API_PREFIX)


@app.exception_handler(RequestValidationError)
def list_invalid_input(_: Request, error: RequestValidationError) -> JSONResponse:
    """Answer 422 without the rejected input, because it can be a password."""
    errors = [
        {name: details[name] for name in ("type", "loc", "msg")}
        for details in error.errors()
    ]
    return JSONResponse({"detail": errors}, status.HTTP_422_UNPROCESSABLE_CONTENT)
