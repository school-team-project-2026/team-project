from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.access_logging import configure_access_logging
from app.core.config import settings
from app.routers.auth import router as auth_router
from app.routers.interest_items import router as interest_items_router
from app.routers.posts import router as posts_router
from app.routers.recommendation_history import (
    router as recommendation_history_router,
)
from app.routers.recommendations import (
    router as recommendations_router,
)

configure_access_logging()

app = FastAPI(title="Team Project API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_credentials=True,
    allow_methods=[
        "GET",
        "POST",
        "PUT",
        "PATCH",
        "DELETE",
        "OPTIONS",
        "HEAD",
    ],
    allow_headers=[
        "Content-Type",
        "Authorization",
        "X-Hobbix-CSRF",
    ],
)

app.include_router(interest_items_router)
app.include_router(recommendations_router)
app.include_router(auth_router)
app.include_router(recommendation_history_router)
app.include_router(posts_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
