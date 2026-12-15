"""Admin endpoints. Disabled unless ADMIN_TOKEN is set; callers send `Authorization: Bearer <token>`.

The token is server-side only and is never sent to the browser, so the UI has no trigger button.
Example: curl -X POST -H "Authorization: Bearer $ADMIN_TOKEN" http://localhost:8000/api/v1/admin/ingest/GBIF
"""

import secrets
from datetime import UTC, datetime, timedelta
from typing import Annotated, Any

from fastapi import APIRouter, BackgroundTasks, Depends, Header, HTTPException, Request
from sqlalchemy import select

from app.jobs.scheduler import run_adapter
from app.models import SourceRun

router = APIRouter(prefix="/api/v1/admin")
# A run that has not finished within this time is treated as crashed, so it no longer blocks new runs.
STALE_AFTER = timedelta(minutes=30)


def require_admin(request: Request, authorization: Annotated[str | None, Header()] = None) -> None:
    token = request.app.state.settings.admin_token
    if not token:
        raise HTTPException(503, "Admin endpoints are disabled: set ADMIN_TOKEN on the server.")
    scheme, _, given = (authorization or "").partition(" ")
    if scheme.lower() != "bearer" or not secrets.compare_digest(given.encode(), token.encode()):
        raise HTTPException(401, "Missing or wrong admin token.", headers={"WWW-Authenticate": "Bearer"})


@router.post("/ingest/{source}", status_code=202, dependencies=[Depends(require_admin)])
def ingest(source: str, request: Request, background: BackgroundTasks) -> dict[str, Any]:
    """Run one source now, in the background. Check progress with GET /api/v1/sources."""
    settings = request.app.state.settings
    adapters = {a.name: a for a in request.app.state.adapters}
    adapter = adapters.get(source)
    if adapter is None:
        raise HTTPException(404, f"Unknown source '{source}'. Use one of: {', '.join(adapters)}")
    if not adapter.enabled(settings):
        raise HTTPException(409, f"{source} is not configured: its credentials are missing on the server.")
    factory = request.app.state.sessionmaker
    with factory() as session:
        since = datetime.now(UTC) - STALE_AFTER
        running = session.scalar(
            select(SourceRun).where(
                SourceRun.source == source,
                SourceRun.finished_at.is_(None),
                SourceRun.started_at >= since.replace(tzinfo=None),
            )
        )
    if running is not None:
        raise HTTPException(
            409, f"{source} is already running (started {running.started_at:%Y-%m-%d %H:%M} UTC)."
        )
    background.add_task(run_adapter, adapter, factory, settings)
    return {"source": source, "status": "started"}
