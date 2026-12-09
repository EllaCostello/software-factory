FILES = "abcdefgh"
EMPTY = "."

# ANSI background colours for chess squares.
LIGHT_SQUARE = "\033[48;5;250m"
DARK_SQUARE = "\033[48;5;238m"

# ANSI foreground colours for the two players.
WHITE_PIECE = "\033[38;5;27m"
BLACK_PIECE = "\033[38;5;196m"

RESET = "\033[0m"


class ChessBoard:
    def __init__(self):
        self.squares = [
            list("rnbqkbnr"),
            list("pppppppp"),
            [EMPTY] * 8,
            [EMPTY] * 8,
            [EMPTY] * 8,
            [EMPTY] * 8,
            list("PPPPPPPP"),
            list("RNBQKBNR"),
        ]
        self.turn = "white"

    def move(self, start, destination):
        start_row, start_column = self._coordinates(start)
        destination_row, destination_column = self._coordinates(destination)
        piece = self.squares[start_row][start_column]

        if piece == EMPTY:
            raise ValueError(f"No piece at {start}")
        if (piece.isupper()) != (self.turn == "white"):
            raise ValueError(f"It is {self.turn}'s turn")

        self.squares[destination_row][destination_column] = piece
        self.squares[start_row][start_column] = EMPTY
        self.turn = "black" if self.turn == "white" else "white"

    @staticmethod
    def _coordinates(square):
        if (
            len(square) != 2
            or square[0] not in FILES
            or square[1] not in "12345678"
        ):
            raise ValueError(f"Invalid square: {square}")
        return 8 - int(square[1]), FILES.index(square[0])

    def __str__(self):
        rows = []
        for row_index, row in enumerate(self.squares):
            cells = []
            for column_index, piece in enumerate(row):
                background = (
                    LIGHT_SQUARE
                    if (row_index + column_index) % 2 == 0
                    else DARK_SQUARE
                )
                if piece == EMPTY:
                    text_colour = ""
                elif piece.isupper():
                    text_colour = WHITE_PIECE
                else:
                    text_colour = BLACK_PIECE
                cells.append(f"{background}{text_colour}{piece}{RESET}")

            rows.append(f"{8 - row_index} {' '.join(cells)}")
        return "\n".join([*rows, "  " + " ".join(FILES)])


def play():
    board = ChessBoard()
    print(board)

    while True:
        try:
            command = input(
                f"{board.turn.capitalize()} to move "
                "(e.g. e2 e4; quit to exit): "
            )
        except EOFError:
            break

        if command.strip().lower() in {"q", "quit", "exit"}:
            break

        try:
            start, destination = command.split()
            board.move(start, destination)
        except ValueError as error:
            print(f"Invalid move: {error}")
            continue

        print(board)


if __name__ == "__main__":
    play()
