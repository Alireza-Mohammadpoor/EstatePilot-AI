from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import get_settings
from app.db import registry  # noqa: F401  (registers all models)
from app.db.session import dispose_engine
from app.integrations.telegram.gateway import TelegramGateway
from app.integrations.telegram.handlers import build_dispatcher


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.telegram = TelegramGateway.from_settings()
    app.state.dispatcher = build_dispatcher()
    yield
    await app.state.telegram.close()
    await dispose_engine()


def create_app() -> FastAPI:
    settings = get_settings()
    production = settings.environment == "production"
    app = FastAPI(
        title=settings.app_name, version="0.1.0", lifespan=lifespan,
        docs_url=None if production else "/docs", openapi_url=None if production else "/openapi.json",
    )
    if settings.cors_origin_list:
        app.add_middleware(
            CORSMiddleware, allow_origins=settings.cors_origin_list, allow_credentials=True,
            allow_methods=["*"], allow_headers=["Authorization", "Content-Type"],
        )
    app.include_router(api_router, prefix=settings.api_v1_prefix)

    @app.get("/health", tags=["health"])
    async def health():
        return {"status": "ok"}

    return app


app = create_app()
