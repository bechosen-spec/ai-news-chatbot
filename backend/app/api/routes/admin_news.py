import math
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from backend.app.api.dependencies.admin import require_admin_key
from backend.app.db.models import (
    AdministrativeAuditLog,
    ArticleCategory,
    DataSource,
    IngestionRun,
    NewsArticle,
)
from backend.app.db.session import get_db
from backend.app.schemas.news import (
    AdminArticlePage,
    AdminArticleSummary,
    AdminOverviewResponse,
    ArticleAdminUpdate,
    IngestionRequest,
    IngestionRunResponse,
    SourceResponse,
)
from backend.app.services.ingestion.rss import punch_adapter
from backend.app.services.ingestion.service import ingest
from backend.app.services.news.query import (
    article_query,
    current_prediction,
    effective_category,
    filter_articles,
    paginate,
    search_statement,
)

router = APIRouter(
    prefix="/api/v1/admin",
    tags=["news-administration"],
    dependencies=[Depends(require_admin_key)],
)
DBSession = Annotated[Session, Depends(get_db)]


@router.get("/overview", response_model=AdminOverviewResponse)
def overview(request: Request, session: DBSession) -> AdminOverviewResponse:
    return AdminOverviewResponse(
        article_count=session.scalar(
            select(func.count()).select_from(NewsArticle).where(NewsArticle.deleted_at.is_(None))
        )
        or 0,
        active_source_count=session.scalar(
            select(func.count()).select_from(DataSource).where(DataSource.is_active.is_(True))
        )
        or 0,
        ingestion_run_count=session.scalar(select(func.count()).select_from(IngestionRun)) or 0,
        failed_ingestion_run_count=session.scalar(
            select(func.count())
            .select_from(IngestionRun)
            .where(IngestionRun.status.in_(("failed", "partial")))
        )
        or 0,
        chat_provider_configured=request.app.state.llm_provider.configured,
        model_available=request.app.state.model_service.available,
    )


@router.get("/sources", response_model=list[SourceResponse])
def admin_sources(session: DBSession):
    return session.scalars(select(DataSource).order_by(DataSource.name)).all()


@router.get("/news", response_model=AdminArticlePage)
def admin_news(
    session: DBSession,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    q: str | None = Query(default=None, min_length=2, max_length=200),
    category: str | None = None,
    source: str | None = None,
) -> AdminArticlePage:
    statement = search_statement(q) if q else article_query()
    statement = filter_articles(statement, category=category, source=source).order_by(
        NewsArticle.published_at.desc(), NewsArticle.collected_at.desc()
    )
    rows, total = paginate(session, statement, page=page, page_size=page_size)
    items = []
    for article in rows:
        prediction = current_prediction(article)
        items.append(
            AdminArticleSummary(
                id=article.id,
                title=article.title,
                excerpt=article.excerpt,
                original_url=article.original_url,
                publisher=article.source.name,
                source_slug=article.source.slug,
                source_category=article.source_category,
                category=effective_category(article),
                published_at=article.published_at,
                collected_at=article.collected_at,
                image_url=article.image_url,
                predicted_category=prediction.predicted_category if prediction else None,
                corrected_category=(
                    article.admin_category.slug if article.admin_category is not None else None
                ),
                is_deleted=article.deleted_at is not None,
                source_metadata=article.source_metadata,
            )
        )
    return AdminArticlePage(
        items=items,
        page=page,
        page_size=page_size,
        total=total,
        pages=math.ceil(total / page_size) if total else 0,
    )


@router.post("/news/ingest", response_model=IngestionRunResponse)
def ingest_news(
    payload: IngestionRequest,
    request: Request,
    session: DBSession,
):
    settings = request.app.state.settings
    adapter = punch_adapter(
        timeout_seconds=settings.ingestion_timeout_seconds,
        retry_limit=settings.ingestion_retry_limit,
        excerpt_max_characters=settings.news_excerpt_max_characters,
    )
    run = ingest(session, adapter, request.app.state.model_service, limit=payload.limit)
    session.add(
        AdministrativeAuditLog(
            actor=request.state.admin_actor,
            action="news.ingest",
            target_type="ingestion_run",
            target_id=run.id,
            details={"source": payload.source, "limit": payload.limit},
        )
    )
    session.commit()
    return run


@router.get("/ingestion-runs", response_model=list[IngestionRunResponse])
def ingestion_runs(session: DBSession, limit: int = Query(default=25, ge=1, le=100)):
    return session.scalars(
        select(IngestionRun)
        .options(selectinload(IngestionRun.failures))
        .order_by(IngestionRun.started_at.desc())
        .limit(limit)
    ).all()


@router.patch("/news/{article_id}")
def update_article(
    article_id: str,
    payload: ArticleAdminUpdate,
    request: Request,
    session: DBSession,
):
    article = session.get(NewsArticle, article_id)
    if article is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Article not found")
    changes: dict[str, object] = {}
    if "category_slug" in payload.model_fields_set:
        if payload.category_slug is None:
            article.admin_category = None
        else:
            category = session.scalar(
                select(ArticleCategory).where(ArticleCategory.slug == payload.category_slug)
            )
            if category is None:
                raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Unknown category")
            article.admin_category = category
        changes["category_slug"] = payload.category_slug
    if "is_deleted" in payload.model_fields_set:
        article.deleted_at = datetime.now(UTC) if payload.is_deleted else None
        changes["is_deleted"] = payload.is_deleted
    if not changes:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, detail="No changes supplied")
    session.add(
        AdministrativeAuditLog(
            actor=request.state.admin_actor,
            action="news.update",
            target_type="news_article",
            target_id=article.id,
            details=changes,
        )
    )
    session.commit()
    return {"id": article.id, "updated": changes}


@router.delete("/news/{article_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_article(article_id: str, request: Request, session: DBSession) -> None:
    article = session.get(NewsArticle, article_id)
    if article is None or article.deleted_at is not None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Article not found")
    article.deleted_at = datetime.now(UTC)
    session.add(
        AdministrativeAuditLog(
            actor=request.state.admin_actor,
            action="news.soft_delete",
            target_type="news_article",
            target_id=article.id,
        )
    )
    session.commit()
