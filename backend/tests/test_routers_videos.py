from fastapi.testclient import TestClient
from app.main import app
from app.routers import videos as videos_router
from app.services.youtube import YoutubeError

client = TestClient(app)


class _FakeYoutubeService:
    def __init__(self, videos=None, error=None):
        self._videos = videos or []
        self._error = error

    def search_opening_videos(self, opening, max_results=None):
        if self._error:
            raise self._error
        return self._videos


def test_search_videos_returns_payload(monkeypatch):
    fake = _FakeYoutubeService(
        videos=[
            {
                "video_id": "abc123",
                "title": "Sicilian Defense Explained",
                "channel": "Chess Channel",
                "description": "desc",
                "published_at": "2024-01-01T00:00:00Z",
                "thumbnail_url": "http://img",
                "view_count": 1000,
                "url": "https://www.youtube.com/watch?v=abc123",
                "embed_url": "https://www.youtube.com/embed/abc123",
            }
        ]
    )
    monkeypatch.setattr(videos_router, "get_youtube_service", lambda: fake)

    response = client.get("/api/v1/videos/Sicilian%20Defense")

    assert response.status_code == 200
    assert response.json()["videos"][0]["video_id"] == "abc123"


def test_search_videos_returns_503_when_youtube_is_unavailable(monkeypatch):
    fake = _FakeYoutubeService(error=YoutubeError("Quota YouTube depasse"))
    monkeypatch.setattr(videos_router, "get_youtube_service", lambda: fake)

    response = client.get("/api/v1/videos/Sicilian")

    assert response.status_code == 503
