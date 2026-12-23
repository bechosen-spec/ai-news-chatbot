"""Authenticated, bounded Vercel Cron endpoint for scheduled news ingestion."""

import hmac
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from sqlalchemy.orm import Session

from backend.app.db.models import AdministrativeAuditLog
from backend.app.db.session import get_db
from backend.app.schemas.news import IngestionRunResponse
from backend.app.services.ingestion.rss import punch_adapter
from backend.app.services.ingestion.service import ingest

router = APIRouter(prefix="/api/v1/cron", tags=["scheduled-jobs"])
DBSession = Annotated[Session, Depends(get_db)]


@router.get("/ingest", response_model=IngestionRunResponse)
def scheduled_ingestion(
    request: Request,
    session: DBSession,
    authorization: Annotated[str | None, Header()] = None,
) -> IngestionRunResponse:
    secret = request.app.state.settings.cron_secret
    if secret is None or not authorization:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Cron authorization required")
    expected = f"Bearer {secret.get_secret_value()}"
    if not hmac.compare_digest(authorization, expected):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Cron authorization required")

    settings = request.app.state.settings
    adapter = punch_adapter(
        timeout_seconds=settings.ingestion_timeout_seconds,
        retry_limit=settings.ingestion_retry_limit,
        excerpt_max_characters=settings.news_excerpt_max_characters,
    )
    run = ingest(session, adapter, request.app.state.model_service, limit=50)
    session.add(
        AdministrativeAuditLog(
            actor="automation:vercel_cron",
            action="news.ingest",
            target_type="ingestion_run",
            target_id=run.id,
            details={"source": "punch", "limit": 50},
        )
    )
    session.commit()
    return run
