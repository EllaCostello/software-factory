from chess.main import ChessBoard, play


def test_board_starts_with_32_pieces_and_white_at_bottom():
    board = ChessBoard()

    assert sum(square != "." for row in board.squares for square in row) == 32
    assert board.squares[0] == list("rnbqkbnr")
    assert board.squares[6] == list("PPPPPPPP")
    assert board.squares[7] == list("RNBQKBNR")
    assert board.turn == "white"


def test_move_transfers_piece_and_alternates_turn():
    board = ChessBoard()

    board.move("e2", "e4")

    assert board.squares[6][4] == "."
    assert board.squares[4][4] == "P"
    assert board.turn == "black"


def test_wrong_color_cannot_move_and_turn_does_not_change():
    board = ChessBoard()

    try:
        board.move("e7", "e5")
    except ValueError as error:
        assert str(error) == "It is white's turn"
    else:
        raise AssertionError("Expected a wrong-turn move to fail")

    assert board.turn == "white"


def test_cli_prints_updated_board_after_move(monkeypatch, capsys):
    commands = iter(["e2 e4", "quit"])
    prompts = []

    def fake_input(prompt):
        prompts.append(prompt)
        return next(commands)

    monkeypatch.setattr("builtins.input", fake_input)

    play()

    output = capsys.readouterr().out
    assert "4 . . . . P . . ." in output
    assert prompts[0].startswith("White to move")
    assert prompts[1].startswith("Black to move")
