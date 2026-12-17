"""FastAPI app: the API under /api and the frontend at /."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api.admin import router as admin_router
from app.api.imagery import router as imagery_router
from app.api.routes import router
from app.config import Settings, get_settings
from app.db import make_engine, make_sessionmaker, migrate
from app.imagery import CdseClient
from app.seed.demo import seed_demo
from app.sources import ADAPTERS


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    logging.basicConfig(level=settings.log_level)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        migrate(settings.database_url)
        engine = make_engine(settings.database_url)
        app.state.sessionmaker = make_sessionmaker(engine)
        if settings.seed_demo:
            with app.state.sessionmaker() as session:
                seed_demo(session)
        yield
        engine.dispose()

    app = FastAPI(title="Earth Observatory API", version="0.1.0", lifespan=lifespan)
    app.state.settings = settings
    app.state.adapters = ADAPTERS
    app.state.cdse = CdseClient(settings)
    # Before `router`: its /api/v1/{collection}/{id} would otherwise match /api/v1/imagery/{alert_id}.
    app.include_router(imagery_router)
    app.include_router(router)
    app.include_router(admin_router)
    if settings.frontend_dir.is_dir():
        # Mounted last so /api routes win.
        app.mount("/", StaticFiles(directory=settings.frontend_dir, html=True), name="frontend")
    return app


app = create_app()
