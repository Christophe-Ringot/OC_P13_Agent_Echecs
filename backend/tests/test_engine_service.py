import pytest
from app.services import engine as engine_module
from app.services.engine import EngineError, EngineService

STARTING_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"


class _FakeStockfish:
    def __init__(self, path, depth):
        self.path = path
        self.depth = depth

    def is_fen_valid(self, fen):
        return fen != "bad-fen"

    def set_fen_position(self, fen):
        self.fen = fen

    def get_evaluation(self):
        return {"type": "cp", "value": 35}

    def get_best_move(self):
        return "e2e4"


def test_evaluate_returns_expected_shape(monkeypatch):
    monkeypatch.setattr(engine_module, "Stockfish", _FakeStockfish)
    monkeypatch.setattr(engine_module.shutil, "which", lambda name: "/usr/bin/stockfish")

    service = EngineService(path="stockfish", depth=12, timeout=2.0)
    result = service.evaluate(STARTING_FEN)

    assert result == {
        "score_type": "cp",
        "score": 35,
        "best_move": "e2e4",
        "depth": 12,
        "side_to_move": "white",
    }


def test_evaluate_rejects_fen_refused_by_engine(monkeypatch):
    monkeypatch.setattr(engine_module, "Stockfish", _FakeStockfish)
    monkeypatch.setattr(engine_module.shutil, "which", lambda name: "/usr/bin/stockfish")

    service = EngineService(path="stockfish")
    with pytest.raises(EngineError):
        service.evaluate("bad-fen")


def test_missing_binary_raises_engine_error(monkeypatch):
    monkeypatch.setattr(engine_module.shutil, "which", lambda name: None)
    monkeypatch.setattr(engine_module.os.path, "isfile", lambda path: False)

    service = EngineService(path="does-not-exist")
    with pytest.raises(EngineError, match="introuvable"):
        service.evaluate(STARTING_FEN)
