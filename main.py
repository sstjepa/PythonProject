import warnings
from typing import Literal

warnings.filterwarnings("ignore", message=".*pkg_resources.*")

from enums import Player, GameMode, AIDifficulty
from game import AtollGame
from gui import AtollGUI


def get_board_size() -> int | None:
    while True:
        try:
            n_input = input("\nUnesite dužinu stranice table (3-9, preporučeno 5) [Default: 5]: ")
            n = 5 if n_input.strip() == "" else int(n_input)
            if n % 2 == 0:
                print("Greška: Dužina stranice mora biti neparan broj!")
                continue
            if n < 3 or n > 9:
                print("Greška: Dužina stranice mora biti između 3 i 9!")
                continue
            return n
        except ValueError:
            print("Greška: Unesite validan broj!")


def get_game_mode() -> GameMode:
    print("\nIzbor moda igre:")
    print("1. Čovek vs Čovek")
    print("2. Čovek vs Računar")

    while True:
        try:
            mode_input = input("Izaberite mod (1-2) [Default 1]: ")
            mode_choice = int(mode_input) if mode_input.strip() else 1
            if mode_choice == 1:
                return GameMode.HUMAN_VS_HUMAN
            elif mode_choice == 2:
                return GameMode.HUMAN_VS_COMPUTER
            else:
                print("Greška: Izaberite 1 ili 2!")
        except ValueError:
            print("Greška: Unesite validan broj!")


def get_starting_player() -> Player:
    print("\nKo igra pocetni igrac?")
    print("1. GREEN (X)")
    print("2. RED (O)")

    while True:
        try:
            first_input = input("Izaberite (1-2) [Default 1]: ")
            first_choice = int(first_input) if first_input.strip() else 1
            if first_choice == 1:
                return Player.GREEN
            elif first_choice == 2:
                return Player.RED
            else:
                print("Greška: Izaberite 1 ili 2!")
        except ValueError:
            print("Greška: Unesite validan broj!")


def get_ai_difficulty() -> AIDifficulty:
    print("\nIzaberite težinu AI protivnika:")
    print("1. Lako (brz, manje pametan)")
    print("2. Srednje (balansiran)")
    print("3. Teško (sporiji, pametniji)")
    print("4. Veoma teško (najsporiji, najpametniji)")

    difficulties = [AIDifficulty.EASY, AIDifficulty.MEDIUM, AIDifficulty.HARD, AIDifficulty.VERY_HARD]

    while True:
        try:
            diff_input = input("Izaberite težinu (1-4) [Default 2]: ")
            diff_choice = int(diff_input) if diff_input.strip() else 2
            if 1 <= diff_choice <= 4:
                difficulty = difficulties[diff_choice - 1]
                print(
                    f"Izabrana težina: {difficulty.display_name} (dubina={difficulty.depth}, vreme={difficulty.time_limit}s)")
                return difficulty
            else:
                print("Greška: Izaberite broj od 1 do 4!")
        except ValueError:
            print("Greška: Unesite validan broj!")


def get_human_player() -> Literal[Player.RED, Player.GREEN] | None:
    print("\nKoji igrač ste vi?")
    print("1. GREEN (X)")
    print("2. RED (O)")

    while True:
        try:
            h_in = input("Izaberite (1-2): ")
            if not h_in.strip():
                continue
            h_c = int(h_in)
            if h_c == 1:
                return Player.GREEN
            elif h_c == 2:
                return Player.RED
            else:
                print("Greška: Izaberite 1 ili 2!")
        except ValueError:
            print("Greška: Unesite validan broj!")


def setup_game() -> AtollGame:
    print("=" * 50)
    print("ATOLL GAME - Setup")
    print("=" * 50)

    n = get_board_size()
    game = AtollGame(n)

    game.game_mode = get_game_mode()
    game.current_player = get_starting_player()

    if game.game_mode == GameMode.HUMAN_VS_COMPUTER:
        game.human_player = get_human_player()
        game.ai_difficulty = get_ai_difficulty()

    print("\n" + "=" * 50)
    print("Igra je spremna! Pokrećem GUI...")
    print("=" * 50)
    return game


def main():
    game = setup_game()
    gui = AtollGUI(game)
    gui.run()


if __name__ == "__main__":
    main()
