from shared.news import NewsSourceDescriptor


class EmptyAdapter:
    descriptor = NewsSourceDescriptor(
        slug="punch",
        name="Punch",
        base_url="https://punch.example",
        feed_url="https://punch.example/feed.xml",
        terms_url="https://punch.example/terms",
    )
    failures = []

    def fetch(self, *, limit=None):
        assert limit == 50
        return []


def test_cron_requires_secret_and_runs_bounded_ingestion(client, monkeypatch):
    path = "/api/v1/cron/ingest"
    assert client.get(path).status_code == 401
    assert client.get(path, headers={"Authorization": "Bearer wrong"}).status_code == 401

    from backend.app.api.routes import cron

    monkeypatch.setattr(cron, "punch_adapter", lambda **_: EmptyAdapter())
    response = client.get(path, headers={"Authorization": "Bearer test-cron-secret"})

    assert response.status_code == 200
    assert response.json()["status"] == "completed"
    assert response.json()["requested_limit"] == 50
