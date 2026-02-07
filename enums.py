from enum import Enum


class Player(Enum):
    GREEN = "X"
    RED = "O"
    EMPTY = " "

    def __str__(self) -> str:
        if self == Player.GREEN:
            return "GREEN (X)"
        return "RED (O)" if self == Player.RED else "EMPTY"


class GameMode(Enum):
    HUMAN_VS_HUMAN = 1
    HUMAN_VS_COMPUTER = 2


class AIDifficulty(Enum):
    EASY = (2, 1.0, "Lako")
    MEDIUM = (3, 2.0, "Srednje")
    HARD = (4, 3.0, "Teško")
    VERY_HARD = (5, 5.0, "Veoma teško")

    def __init__(self, depth: int, time_limit: float, display_name: str):
        self.depth = depth
        self.time_limit = time_limit
        self.display_name = display_name
