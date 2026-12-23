"""Ephemeral real FastAPI application used only by Playwright full-stack tests."""

from datetime import UTC, datetime

from sqlalchemy import select

from backend.app.core.config import Settings
from backend.app.db.base import Base
from backend.app.db.models import ArticleCategory, DataSource, NewsArticle, Role, User
from backend.app.main import create_app
from backend.app.services.auth import hash_password
from backend.app.services.llm import GeneratedAnswer
from backend.app.services.retrieval.index import index_article


class BrowserTestProvider:
    name = "browser-test-provider"
    configured = True

    async def generate(self, *, system_prompt: str, user_prompt: str) -> GeneratedAnswer:
        return GeneratedAnswer(
            answer=(
                "The stored publisher excerpt says lawmakers debated technology policy in Abuja."
            ),
            citation_ids=["S1"],
            limitations=["This answer uses a short publisher excerpt, not the full article."],
        )


app = create_app(
    Settings(
        database_url="sqlite://",
        allowed_origins=["http://127.0.0.1:5173"],
        auth_rate_limit=50,
    )
)
Base.metadata.create_all(app.state.engine)
app.state.llm_provider = BrowserTestProvider()

with app.state.session_factory() as session:
    source = DataSource(
        name="Fixture News",
        slug="fixture",
        base_url="https://publisher.test",
        ingestion_method="rss",
        is_active=True,
        last_success_at=datetime.now(UTC),
    )
    category = ArticleCategory(slug="politics", display_name="Politics")
    tech_category = ArticleCategory(slug="tech", display_name="Technology")
    article = NewsArticle(
        source=source,
        category=category,
        title="Assembly debates digital economy bill",
        content="",
        excerpt="Lawmakers debated technology policy in Abuja.",
        original_url="https://publisher.test/digital-economy-bill",
        content_hash="b" * 64,
        source_category="politics",
        source_metadata={"fixture_guid": "e2e-article-guid"},
        published_at=datetime.now(UTC),
    )
    admin = User(
        email="browser-admin@example.test",
        display_name="Browser Administrator",
        password_hash=hash_password("browser test admin password"),
        is_active=True,
        roles=[Role(name="admin", description="Browser-test administrator")],
    )
    session.add_all([source, category, tech_category, article, admin])
    session.flush()
    index_article(session, article)
    session.commit()
    assert session.scalar(select(User).where(User.email == admin.email)) is not None
