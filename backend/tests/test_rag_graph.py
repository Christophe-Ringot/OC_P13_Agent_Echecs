from app.services.engine import EngineError
from app.services.lichess import LichessError
from app.services.rag_graph import build_position_agent_graph

STARTING_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"

OPENING_LICHESS_RESULT = {
    "opening": {"eco": "C20", "name": "King's Pawn Game"},
    "total_games": 1000,
    "moves": [
        {
            "uci": "e2e4",
            "san": "e4",
            "games": 1000,
            "white": 500,
            "draws": 300,
            "black": 200,
            "average_rating": 2400,
        }
    ],
}

OUT_OF_BOOK_LICHESS_RESULT = {"opening": None, "total_games": 0, "moves": []}

ENGINE_RESULT = {
    "score_type": "cp",
    "score": 20,
    "best_move": "e2e4",
    "depth": 15,
    "side_to_move": "white",
}


class FakeLichess:
    def __init__(self, result=None, error=None):
        self._result = result
        self._error = error

    def get_opening_moves(self, fen, database=None):
        if self._error:
            raise self._error
        return self._result


class FakeEngine:
    def __init__(self, result=None, error=None):
        self._result = result
        self._error = error

    def evaluate(self, fen):
        if self._error:
            raise self._error
        return self._result


class FakeEmbedding:
    def embed_query(self, text):
        return [0.1, 0.2, 0.3]


class FakeVectorStore:
    def __init__(self, hits=None):
        self._hits = hits or []

    def search(self, query_embedding, top_k, opening_filter=None):
        return self._hits


class FakeYoutube:
    def __init__(self, videos=None, error=None):
        self._videos = videos or []
        self._error = error

    def search_opening_videos(self, opening, max_results=None):
        if self._error:
            raise self._error
        return self._videos


def _build_graph(lichess, engine, embedding=None, vector_store=None, youtube=None):
    return build_position_agent_graph(
        lichess_service=lichess,
        engine_service=engine,
        embedding_service=embedding or FakeEmbedding(),
        vector_store=vector_store or FakeVectorStore(),
        youtube_service=youtube or FakeYoutube(),
    )


def _invoke(graph, fen=STARTING_FEN):
    return graph.invoke({"fen": fen, "database": None, "top_k": 4, "tools_used": []})


def test_theoretical_position_runs_lichess_stockfish_and_rag_branch():
    graph = _build_graph(
        lichess=FakeLichess(result=OPENING_LICHESS_RESULT),
        engine=FakeEngine(result=ENGINE_RESULT),
        vector_store=FakeVectorStore(
            hits=[{"text": "chunk", "opening": "King's Pawn Game", "source": "src", "score": 0.9}]
        ),
        youtube=FakeYoutube(videos=[{"video_id": "abc", "title": "King's Pawn Game explained"}]),
    )

    final_state = _invoke(graph)

    assert final_state["theoretical"] is True
    assert final_state["opening"] == "King's Pawn Game"
    # Stockfish est bien interroge meme si la position est theorique.
    assert final_state["evaluation"]["best_move"] == "e2e4"
    assert len(final_state["results"]) == 1
    assert len(final_state["videos"]) == 1
    assert set(final_state["tools_used"]) == {
        "lichess",
        "stockfish",
        "embeddings",
        "milvus",
        "youtube",
    }


def test_out_of_book_position_skips_rag_branch_but_still_evaluates():
    graph = _build_graph(
        lichess=FakeLichess(result=OUT_OF_BOOK_LICHESS_RESULT),
        engine=FakeEngine(result=ENGINE_RESULT),
    )

    final_state = _invoke(graph)

    assert final_state["theoretical"] is False
    assert final_state.get("results", []) == []
    assert final_state.get("videos", []) == []
    assert "milvus" not in final_state["tools_used"]
    assert "youtube" not in final_state["tools_used"]
    assert "lichess" in final_state["tools_used"]
    assert "stockfish" in final_state["tools_used"]


def test_agent_degrades_gracefully_when_lichess_is_unavailable():
    graph = _build_graph(
        lichess=FakeLichess(error=LichessError("Lichess indisponible")),
        engine=FakeEngine(result=ENGINE_RESULT),
    )

    final_state = _invoke(graph)

    assert final_state["lichess_error"] == "Lichess indisponible"
    assert final_state["theoretical"] is False
    assert final_state["evaluation"]["best_move"] == "e2e4"
    assert "lichess:unavailable" in final_state["tools_used"]
    assert "stockfish" in final_state["tools_used"]


def test_agent_degrades_gracefully_when_stockfish_is_unavailable():
    graph = _build_graph(
        lichess=FakeLichess(result=OPENING_LICHESS_RESULT),
        engine=FakeEngine(error=EngineError("Stockfish indisponible")),
    )

    final_state = _invoke(graph)

    assert final_state["evaluation"] is None
    assert final_state["stockfish_error"] == "Stockfish indisponible"
    assert final_state["theoretical"] is True
    assert "stockfish:unavailable" in final_state["tools_used"]
