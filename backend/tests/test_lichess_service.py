import httpx
import pytest
from app.services.lichess import LichessError, LichessService


def _response(status_code, json_data=None):
    request = httpx.Request("GET", "https://explorer.lichess.ovh/masters")
    return httpx.Response(status_code, json=json_data or {}, request=request)


def test_get_opening_moves_normalizes_payload(monkeypatch):
    payload = {
        "opening": {"eco": "C60", "name": "Ruy Lopez"},
        "white": 10,
        "draws": 5,
        "black": 5,
        "moves": [
            {"uci": "e7e5", "san": "e5", "white": 4, "draws": 2, "black": 2, "averageRating": 2400},
        ],
    }
    monkeypatch.setattr(httpx, "get", lambda *a, **k: _response(200, payload))

    service = LichessService()
    result = service.get_opening_moves("fen")

    assert result["opening"] == {"eco": "C60", "name": "Ruy Lopez"}
    assert result["total_games"] == 20
    assert result["moves"][0] == {
        "uci": "e7e5",
        "san": "e5",
        "games": 8,
        "white": 4,
        "draws": 2,
        "black": 2,
        "average_rating": 2400,
    }


def test_timeout_raises_lichess_error(monkeypatch):
    def raise_timeout(*args, **kwargs):
        raise httpx.TimeoutException("too slow")

    monkeypatch.setattr(httpx, "get", raise_timeout)

    with pytest.raises(LichessError):
        LichessService().get_opening_moves("fen")


def test_unauthorized_response_hints_at_missing_token(monkeypatch):
    def raise_401(*args, **kwargs):
        raise httpx.HTTPStatusError("unauthorized", request=None, response=_response(401))

    monkeypatch.setattr(httpx, "get", raise_401)

    with pytest.raises(LichessError, match="LICHESS_TOKEN"):
        LichessService().get_opening_moves("fen")


def test_rate_limit_response_raises_lichess_error(monkeypatch):
    def raise_429(*args, **kwargs):
        raise httpx.HTTPStatusError("too many requests", request=None, response=_response(429))

    monkeypatch.setattr(httpx, "get", raise_429)

    with pytest.raises(LichessError, match="Limite"):
        LichessService().get_opening_moves("fen")
