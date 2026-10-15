import chess
import pytest
from app.chess_utils import InvalidFEN, legal_moves_uci, parse_fen

STARTING_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"


def test_parse_fen_valid_returns_board():
    board = parse_fen(STARTING_FEN)
    assert isinstance(board, chess.Board)
    assert board.turn is True


def test_parse_fen_malformed_string_raises():
    with pytest.raises(InvalidFEN):
        parse_fen("not a fen")


def test_parse_fen_illegal_position_raises():
    with pytest.raises(InvalidFEN):
        parse_fen("8/8/8/8/8/8/8/8 w - - 0 1")


def test_legal_moves_uci_from_starting_position():
    board = parse_fen(STARTING_FEN)
    moves = legal_moves_uci(board)

    assert len(moves) == 20
    assert "e2e4" in moves
    assert "g1f3" in moves
