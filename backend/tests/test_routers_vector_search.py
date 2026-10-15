from fastapi.testclient import TestClient
from app.main import app
from app.routers import vector_search as vector_search_router
from app.services.vector_store import VectorStoreError

client = TestClient(app)


def test_vector_search_returns_results(monkeypatch):
    monkeypatch.setattr(
        vector_search_router,
        "run_vector_search",
        lambda query, opening=None, top_k=None: {
            "results": [
                {"text": "chunk", "opening": "Sicilian Defense", "source": "wiki", "score": 0.8}
            ],
            "videos": [],
        },
    )

    response = client.get("/api/v1/vector-search", params={"opening": "Sicilian Defense"})

    assert response.status_code == 200
    payload = response.json()
    assert payload["results"][0]["opening"] == "Sicilian Defense"


def test_vector_search_returns_503_when_milvus_is_unavailable(monkeypatch):
    def raise_error(query, opening=None, top_k=None):
        raise VectorStoreError("Milvus indisponible")

    monkeypatch.setattr(vector_search_router, "run_vector_search", raise_error)

    response = client.get("/api/v1/vector-search", params={"opening": "Sicilian Defense"})

    assert response.status_code == 503
