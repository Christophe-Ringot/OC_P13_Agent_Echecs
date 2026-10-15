from urllib.parse import quote
from fastapi.testclient import TestClient
from app.main import app
from app.routers import chess_agent
from app.services.engine import EngineError
from app.services.lichess import LichessError
from app.services.vector_store import VectorStoreError

client = TestClient(app)

VALID_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
VALID_FEN_PATH = quote(VALID_FEN, safe="")


def test_moves_rejects_invalid_fen():
    response = client.get("/api/v1/moves/not-a-fen")

    assert response.status_code == 422


def test_moves_filters_illegal_moves_and_returns_payload(monkeypatch):
    monkeypatch.setattr(
        chess_agent.lichess_service,
        "get_opening_moves",
        lambda fen, database=None: {
            "opening": {"eco": "C20", "name": "King's Pawn Game"},
            "total_games": 10,
            "moves": [
                {
                    "uci": "e2e4",
                    "san": "e4",
                    "games": 10,
                    "white": 5,
                    "draws": 3,
                    "black": 2,
                    "average_rating": 2300,
                },
                {
                    "uci": "z9z9",
                    "san": "??",
                    "games": 1,
                    "white": 1,
                    "draws": 0,
                    "black": 0,
                    "average_rating": None,
                },
            ],
        },
    )

    response = client.get(f"/api/v1/moves/{VALID_FEN_PATH}")

    assert response.status_code == 200
    payload = response.json()
    assert payload["theoretical"] is True
    assert [m["uci"] for m in payload["moves"]] == ["e2e4"]


def test_moves_returns_502_when_lichess_is_unavailable(monkeypatch):
    def raise_error(fen, database=None):
        raise LichessError("Lichess indisponible")

    monkeypatch.setattr(chess_agent.lichess_service, "get_opening_moves", raise_error)

    response = client.get(f"/api/v1/moves/{VALID_FEN_PATH}")

    assert response.status_code == 502


def test_evaluate_rejects_invalid_fen():
    response = client.get("/api/v1/evaluate/not-a-fen")

    assert response.status_code == 422


def test_evaluate_returns_503_when_stockfish_is_unavailable(monkeypatch):
    def raise_error(fen):
        raise EngineError("Stockfish indisponible")

    monkeypatch.setattr(chess_agent.engine_service, "evaluate", raise_error)

    response = client.get(f"/api/v1/evaluate/{VALID_FEN_PATH}")

    assert response.status_code == 503


def test_agent_endpoint_returns_full_analysis(monkeypatch):
    monkeypatch.setattr(
        chess_agent,
        "run_position_agent",
        lambda fen, database=None: {
            "theoretical": True,
            "opening": "King's Pawn Game",
            "opening_eco": "C20",
            "total_games": 10,
            "moves": [],
            "evaluation": {
                "score_type": "cp",
                "score": 20,
                "best_move": "e2e4",
                "depth": 15,
                "side_to_move": "white",
            },
            "results": [],
            "videos": [],
            "tools_used": ["lichess", "stockfish"],
            "lichess_error": None,
            "stockfish_error": None,
            "video_error": None,
        },
    )

    response = client.get(f"/api/v1/agent/{VALID_FEN_PATH}")

    assert response.status_code == 200
    payload = response.json()
    assert payload["opening"]["name"] == "King's Pawn Game"
    assert payload["evaluation"]["best_move"] == "e2e4"


def test_agent_endpoint_returns_503_when_vector_store_is_unavailable(monkeypatch):
    def raise_error(fen, database=None):
        raise VectorStoreError("Milvus indisponible")

    monkeypatch.setattr(chess_agent, "run_position_agent", raise_error)

    response = client.get(f"/api/v1/agent/{VALID_FEN_PATH}")

    assert response.status_code == 503
