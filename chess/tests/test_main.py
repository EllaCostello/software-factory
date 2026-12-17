import re

from chess.main import (
    BLACK_PIECE,
    DARK_SQUARE,
    LIGHT_SQUARE,
    RESET,
    WHITE_PIECE,
    ChessBoard,
    play,
)


ANSI_ESCAPE = re.compile(r"\033\[[0-9;]*m")


def strip_ansi(text):
    return ANSI_ESCAPE.sub("", text)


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


def test_save_and_load_restore_board_and_turn(tmp_path):
    filename = tmp_path / "game.dat"
    board = ChessBoard()
    board.move("e2", "e4")
    board.save(filename)

    loaded_board = ChessBoard.load(filename)

    assert loaded_board.squares == board.squares
    assert loaded_board.turn == "black"


def test_load_rejects_invalid_saved_game(tmp_path):
    filename = tmp_path / "game.dat"
    filename.write_text('{"squares": [], "turn": "white"}', encoding="utf-8")

    try:
        ChessBoard.load(filename)
    except ValueError as error:
        assert str(error) == "Invalid saved game"
    else:
        raise AssertionError("Expected an invalid saved game to fail")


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

    output = strip_ansi(capsys.readouterr().out)
    assert "4 . . . . P . . ." in output
    assert prompts[0].startswith("White to move")
    assert prompts[1].startswith("Black to move")


def test_cli_help_lists_commands_without_changing_turn(monkeypatch, capsys):
    commands = iter(["help", "quit"])
    prompts = []

    def fake_input(prompt):
        prompts.append(prompt)
        return next(commands)

    monkeypatch.setattr("builtins.input", fake_input)

    play()

    output = strip_ansi(capsys.readouterr().out)
    help_lines = output.splitlines()[-5:]
    assert help_lines == [
        "Move: enter two squares (e.g. e2 e4)",
        "save: save the game",
        "load: load a saved game",
        "help: show this help",
        "quit: exit the game",
    ]
    assert prompts[0].startswith("White to move")
    assert prompts[1].startswith("White to move")


def test_cli_saves_and_loads_game_on_commands(monkeypatch, capsys, tmp_path):
    commands = iter(["e2 e4", "save", "e7 e5", "load", "quit"])
    prompts = []

    def fake_input(prompt):
        prompts.append(prompt)
        return next(commands)

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("builtins.input", fake_input)

    play()

    output = strip_ansi(capsys.readouterr().out)
    assert (tmp_path / "game.dat").exists()
    assert "Game saved to game.dat" in output
    assert prompts[-1].startswith("Black to move")


def test_board_uses_different_square_and_piece_colours():
    board = ChessBoard()

    output = str(board)

    assert LIGHT_SQUARE in output
    assert DARK_SQUARE in output
    assert WHITE_PIECE in output
    assert BLACK_PIECE in output
    assert RESET in output
    assert strip_ansi(output).splitlines()[0].startswith("8 r ")
