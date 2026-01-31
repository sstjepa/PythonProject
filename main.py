import pygame
import math
import sys
from enum import Enum
from typing import Tuple, List, Optional, Set

WINDOW_WIDTH = 1100
WINDOW_HEIGHT = 950
BOARD_CENTER_X = 550
BOARD_CENTER_Y = 480
HEX_RADIUS = 28
HEX_SPACING = HEX_RADIUS * 1.35

BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
LIGHT_GRAY = (220, 220, 220)
DARK_GRAY = (100, 100, 100)
GREEN = (50, 150, 50)
RED = (220, 30, 60)
BLUE = (70, 130, 180)
CREAM = (245, 245, 220)
PURPLE = (128, 0, 128)
GOLD = (255, 215, 0)


class Player(Enum):
    GREEN = "X"
    RED = "O"
    EMPTY = " "


class GameMode(Enum):
    HUMAN_VS_HUMAN = 1
    HUMAN_VS_COMPUTER = 2


class AtollGame:

    def __init__(self, board_size: int = 5):
        if board_size % 2 == 0:
            raise ValueError("Dužina stranice mora biti neparan broj!")
        if board_size < 3 or board_size > 9:
            raise ValueError("Dužina stranice mora biti između 3 i 9!")

        self.n = board_size
        self.island_length = (board_size - 1) // 2
        self.num_islands = 12
        self.min_islands_to_win = self.num_islands // 2 + 1

        self.board = {}
        self.islands = []
        self.island_map = {}
        self.valid_positions = set()
        self.island_positions = set()

        self._initialize_board()

        self.current_player = Player.GREEN
        self.game_mode = GameMode.HUMAN_VS_HUMAN
        self.human_player = Player.GREEN
        self.game_over = False
        self.winner = None

    def _initialize_board(self):
        self.board.clear()
        self.valid_positions.clear()
        self.island_positions.clear()
        self.island_map.clear()
        self.islands = []

        n = self.n

        inner_radius = n - 1
        for q in range(-inner_radius, inner_radius + 1):
            r1 = max(-inner_radius, -q - inner_radius)
            r2 = min(inner_radius, -q + inner_radius)
            for r in range(r1, r2 + 1):
                self.valid_positions.add((q, r))
                self.board[(q, r)] = Player.EMPTY

        radius = n
        q, r = 0, -radius
        directions = [(1, 0), (0, 1), (-1, 1), (-1, 0), (0, -1), (1, -1)]

        corners = {
            (0, -radius), (radius, -radius), (radius, 0),
            (0, radius), (-radius, radius), (-radius, 0)
        }

        raw_ring = []
        for dq, dr in directions:
            for _ in range(radius):
                raw_ring.append((q, r))
                q += dq
                r += dr

        island_candidates = [pos for pos in raw_ring if pos not in corners]

        shift = 2
        if len(island_candidates) > shift:
            island_candidates = island_candidates[shift:] + island_candidates[:shift]

        island_len = self.island_length
        colors = [Player.GREEN, Player.RED]
        current_island_nodes = []

        for i, pos in enumerate(island_candidates):
            island_idx = i // island_len
            player = colors[island_idx % 2]

            self.valid_positions.add(pos)
            self.island_positions.add(pos)
            self.board[pos] = player
            current_island_nodes.append(pos)

            if (i + 1) % island_len == 0:
                current_island_idx = len(self.islands)
                self.islands.append((player, list(current_island_nodes)))

                for node in current_island_nodes:
                    self.island_map[node] = current_island_idx

                current_island_nodes = []

    def is_valid_move(self, q: int, r: int) -> bool:
        return (q, r) in self.valid_positions and \
            (q, r) not in self.island_positions and \
            self.board[(q, r)] == Player.EMPTY

    def make_move(self, q: int, r: int) -> bool:
        if self.game_over:
            return False

        if not self.is_valid_move(q, r):
            return False

        player = self.current_player
        self.board[(q, r)] = player

        if self.check_victory(player):
            self.winner = player
            self.game_over = True
        else:
            self.current_player = Player.RED if self.current_player == Player.GREEN else Player.GREEN

        return True

    def get_available_moves(self) -> List[Tuple[int, int]]:
        return [(q, r) for (q, r) in self.valid_positions
                if (q, r) not in self.island_positions and self.board[(q, r)] == Player.EMPTY]

    def check_victory(self, player: Player) -> bool:
        player_nodes = [pos for pos, p in self.board.items() if p == player]
        if not player_nodes:
            return False

        visited = set()
        components = []

        directions = [(1, 0), (0, 1), (-1, 1), (-1, 0), (0, -1), (1, -1)]

        for start_node in player_nodes:
            if start_node in visited:
                continue

            component = set()
            stack = [start_node]
            visited.add(start_node)

            while stack:
                curr = stack.pop()
                component.add(curr)

                cq, cr = curr
                for dq, dr in directions:
                    neighbor = (cq + dq, cr + dr)
                    if neighbor in self.board and self.board[neighbor] == player and neighbor not in visited:
                        visited.add(neighbor)
                        stack.append(neighbor)

            components.append(component)

        for comp in components:
            connected_island_indices = set()
            for pos in comp:
                if pos in self.island_map:
                    connected_island_indices.add(self.island_map[pos])

            if len(connected_island_indices) < 2:
                continue

            indices_list = list(connected_island_indices)
            for i in range(len(indices_list)):
                for j in range(i + 1, len(indices_list)):
                    idx1 = indices_list[i]
                    idx2 = indices_list[j]

                    if self._check_path_score(idx1, idx2):
                        return True
        return False

    def _check_path_score(self, idx1: int, idx2: int) -> bool:
        total_islands = self.num_islands
        diff = abs(idx1 - idx2)

        path1_len = diff + 1
        path2_len = total_islands - diff + 1

        score = min(path1_len, path2_len)

        return score >= self.min_islands_to_win


class AtollGUI:

    def __init__(self, game: AtollGame):
        pygame.init()
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("Atoll Game")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 28)
        self.title_font = pygame.font.Font(None, 42)
        self.small_font = pygame.font.Font(None, 22)
        self.label_font = pygame.font.Font(None, 30)
        self.large_font = pygame.font.Font(None, 80)

        self.game = game
        self.selected_hex = None
        self.hex_positions = {}

        self._calculate_hex_positions()

    def _calculate_hex_positions(self):
        self.hex_positions = {}
        for (q, r) in self.game.valid_positions:
            x, y = self._hex_to_pixel(q, r)
            self.hex_positions[(q, r)] = (x, y)

    def _hex_to_pixel(self, q: int, r: int) -> Tuple[float, float]:
        x = BOARD_CENTER_X + HEX_SPACING * 1.5 * q
        y = BOARD_CENTER_Y + HEX_SPACING * math.sqrt(3) * (r + q / 2.0)
        return (x, y)

    def _pixel_to_hex(self, px: int, py: int) -> Optional[Tuple[int, int]]:
        min_dist = float('inf')
        closest_hex = None
        for (q, r), (hx, hy) in self.hex_positions.items():
            dist = math.sqrt((px - hx) ** 2 + (py - hy) ** 2)
            if dist < min_dist and dist < HEX_RADIUS * 1.2:
                min_dist = dist
                closest_hex = (q, r)
        return closest_hex

    def _draw_hexagon(self, surface, x: float, y: float, radius: float, color, width: int = 0):
        points = []
        for i in range(6):
            angle = math.radians(60 * i)
            px = x + radius * math.cos(angle)
            py = y + radius * math.sin(angle)
            points.append((px, py))
        pygame.draw.polygon(surface, color, points, width)

    def _draw_stone(self, surface, x: float, y: float, player: Player):
        if player == Player.GREEN:
            color = GREEN
            shadow_color = (20, 80, 20)
        elif player == Player.RED:
            color = RED
            shadow_color = (150, 10, 30)
        else:
            return
        pygame.draw.circle(surface, shadow_color, (int(x + 2), int(y + 2)), HEX_RADIUS - 9)
        pygame.draw.circle(surface, color, (int(x), int(y)), HEX_RADIUS - 9)
        pygame.draw.circle(surface, BLACK, (int(x), int(y)), HEX_RADIUS - 9, 2)

    def _draw_labels(self):
        inner_hexes = [pos for pos in self.game.valid_positions if pos not in self.game.island_positions]
        if not inner_hexes:
            return

        all_ys = [self.hex_positions[pos][1] for pos in inner_hexes]
        all_xs = [self.hex_positions[pos][0] for pos in inner_hexes]

        global_top_y = min(all_ys)
        global_bottom_y = max(all_ys)
        global_left_x = min(all_xs)
        global_right_x = max(all_xs)

        qs = sorted(list(set(q for q, r in inner_hexes)))
        letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

        for i, q in enumerate(qs):
            col_hexes = [pos for pos in inner_hexes if pos[0] == q]
            if not col_hexes: continue

            x_pos = self.hex_positions[col_hexes[0]][0]

            letter = letters[i % 26]
            label = self.label_font.render(letter, True, BLACK)

            self.screen.blit(label, (x_pos - label.get_width() // 2, global_top_y - 90))
            self.screen.blit(label, (x_pos - label.get_width() // 2, global_bottom_y + 75))

        s_groups = {}
        for (q, r) in inner_hexes:
            s = q + r
            if s not in s_groups:
                s_groups[s] = []
            s_groups[s].append((q, r))

        sorted_s = sorted(s_groups.keys(),
                          key=lambda k: sum(self.hex_positions[p][1] for p in s_groups[k]) / len(s_groups[k]))

        left_nums_x = global_left_x - 90
        right_nums_x = global_right_x + 90

        n = self.game.n

        for i, s in enumerate(sorted_s):
            row_num = i + 1
            diag_hexes = s_groups[s]

            diag_hexes.sort(key=lambda p: self.hex_positions[p][0])

            left_hex_y = self.hex_positions[diag_hexes[0]][1]
            right_hex_y = self.hex_positions[diag_hexes[-1]][1]
            # print(f"Row {row_num}: {diag_hexes}")
            # print(f'Left hex y: {left_hex_y}, right hex y: {right_hex_y}')

            offset_y = HEX_RADIUS * 0.3

            label = self.label_font.render(str(row_num), True, BLACK)

            if row_num <= n:
                self.screen.blit(label, (left_nums_x, left_hex_y - label.get_height() // 2 - offset_y))

            if row_num >= n:
                self.screen.blit(label, (right_nums_x, right_hex_y - label.get_height() // 2 - offset_y))

    def draw_board(self):
        self.screen.fill(CREAM)

        title = self.title_font.render("ATOLL GAME", True, PURPLE)
        self.screen.blit(title, (WINDOW_WIDTH // 2 - title.get_width() // 2, 20))

        info_text = f"Board Size: n = {self.game.n}  |  Islands: {self.game.num_islands}  |  To Win: {self.game.min_islands_to_win}"
        info = self.small_font.render(info_text, True, DARK_GRAY)
        self.screen.blit(info, (WINDOW_WIDTH // 2 - info.get_width() // 2, 70))

        if self.game.game_over:
            player_text = f"WINNER: {'GREEN (X)' if self.game.winner == Player.GREEN else 'RED (O)'}"
            player_color = GOLD
        else:
            player_text = f"Current Player: {'GREEN (X)' if self.game.current_player == Player.GREEN else 'RED (O)'}"
            player_color = GREEN if self.game.current_player == Player.GREEN else RED

        player_label = self.font.render(player_text, True, player_color)
        self.screen.blit(player_label, (WINDOW_WIDTH // 2 - player_label.get_width() // 2, 100))

        for (q, r) in self.game.valid_positions:
            if (q, r) not in self.hex_positions: continue

            x, y = self.hex_positions[(q, r)]
            is_island = (q, r) in self.game.island_positions

            if self.selected_hex == (q, r) and not is_island:
                fill = LIGHT_GRAY
                border = BLUE
                w = 3
            else:
                fill = WHITE
                border = BLACK if is_island else DARK_GRAY
                w = 2 if is_island else 1

            self._draw_hexagon(self.screen, x, y, HEX_RADIUS, fill)
            self._draw_hexagon(self.screen, x, y, HEX_RADIUS, border, w)

            player = self.game.board[(q, r)]
            if player != Player.EMPTY:
                self._draw_stone(self.screen, x, y, player)

        self._draw_labels()

        legend_y = WINDOW_HEIGHT - 100
        pygame.draw.circle(self.screen, GREEN, (50, legend_y), 15)
        self.screen.blit(self.font.render("= GREEN (X)", True, BLACK), (75, legend_y - 12))
        pygame.draw.circle(self.screen, RED, (50, legend_y + 40), 15)
        self.screen.blit(self.font.render("= RED (O)", True, BLACK), (75, legend_y + 28))

        if self.game.game_over:
            win_msg = self.large_font.render(f"{self.game.winner.name} WINS!", True, GOLD)
            win_msg_border = self.large_font.render(f"{self.game.winner.name} WINS!", True, BLACK)
            center_x, center_y = WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2

            self.screen.blit(win_msg_border,
                             (center_x - win_msg.get_width() // 2 + 2, center_y - win_msg.get_height() // 2 + 2))
            self.screen.blit(win_msg, (center_x - win_msg.get_width() // 2, center_y - win_msg.get_height() // 2))

        instr = self.small_font.render("ESC - Exit | R - Reset", True, DARK_GRAY)
        self.screen.blit(instr, (WINDOW_WIDTH - 200, WINDOW_HEIGHT - 40))

        pygame.display.flip()

    def _get_field_label(self, q: int, r: int) -> str:
        """Convert axial coordinates (q, r) to field label (e.g., 'D3', 'E5')"""
        # Get all inner hexes (non-island positions)
        inner_hexes = [pos for pos in self.game.valid_positions if pos not in self.game.island_positions]
        if not inner_hexes:
            return "?"

        # Get sorted list of unique q values (columns)
        qs = sorted(list(set(q_val for q_val, r_val in inner_hexes)))

        # Find column letter
        if q not in qs:
            return "?"
        col_index = qs.index(q)
        letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
        col_letter = letters[col_index % 26]

        # Find row number (diagonal number)
        s_groups = {}
        for (q_val, r_val) in inner_hexes:
            s = q_val + r_val
            if s not in s_groups:
                s_groups[s] = []
            s_groups[s].append((q_val, r_val))

        sorted_s = sorted(s_groups.keys())
        s = q + r

        if s not in sorted_s:
            return "?"

        row_num = sorted_s.index(s) + 1

        return f"{col_letter}{row_num}"

    def handle_click(self, pos: Tuple[int, int]) -> bool:
        if self.game.game_over:
            return False

        hex_pos = self._pixel_to_hex(pos[0], pos[1])

        # DEBUG: Print click information
        if hex_pos:
            q, r = hex_pos
            field_label = self._get_field_label(q, r)

            # Determine status
            if (q, r) in self.game.island_positions:
                status = "ostrvo"
                valid = False
            elif self.game.board.get((q, r)) == Player.EMPTY:
                status = "prazno"
                valid = self.game.is_valid_move(q, r)
            elif self.game.board.get((q, r)) == Player.GREEN:
                status = "zauzeto (GREEN)"
                valid = False
            elif self.game.board.get((q, r)) == Player.RED:
                status = "zauzeto (RED)"
                valid = False
            else:
                status = "nepoznato"
                valid = False

            valid_text = "DA" if valid else "NE"
            print(f"Klik na poziciju: (q={q}, r={r}) | Polje: {field_label} | Status: {status} | Validan potez: {valid_text}")
        else:
            print("Klik van table")

        if hex_pos and self.game.is_valid_move(hex_pos[0], hex_pos[1]):
            return self.game.make_move(hex_pos[0], hex_pos[1])
        self.selected_hex = hex_pos
        return False

    def run(self):
        running = True
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    if event.button == 1: self.handle_click(event.pos)
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key == pygame.K_r:
                        n_save = self.game.n
                        mode_save = self.game.game_mode
                        human_save = self.game.human_player

                        self.game = AtollGame(n_save)
                        self.game.game_mode = mode_save
                        self.game.human_player = human_save

                        self._calculate_hex_positions()
                        self.selected_hex = None
            self.draw_board()
            self.clock.tick(60)
        pygame.quit()
        sys.exit()


def setup_game() -> AtollGame:
    print("=" * 50)
    print("ATOLL GAME - Setup")
    print("=" * 50)

    while True:
        try:
            n_input = input("\nUnesite dužinu stranice table (3-9, preporučeno 5) [Default: 5]: ")
            if n_input.strip() == "":
                n = 5
            else:
                n = int(n_input)

            if n % 2 == 0: print("Greška: Dužina stranice mora biti neparan broj!"); continue
            if n < 3 or n > 9: print("Greška: Dužina stranice mora biti između 3 i 9!"); continue
            break
        except ValueError:
            print("Greška: Unesite validan broj!")

    game = AtollGame(n)

    print("\nIzbor moda igre:")
    print("1. Čovek vs Čovek")
    print("2. Čovek vs Računar (Napomena: AI jos nije implementiran u ovoj fazi)")

    while True:
        try:
            mode_input = input("Izaberite mod (1-2) [Default 1]: ")
            mode_choice = int(mode_input) if mode_input.strip() else 1
            if mode_choice == 1:
                game.game_mode = GameMode.HUMAN_VS_HUMAN;
                break
            elif mode_choice == 2:
                game.game_mode = GameMode.HUMAN_VS_COMPUTER;
                break
            else:
                print("Greška: Izaberite 1 ili 2!")
        except ValueError:
            print("Greška: Unesite validan broj!")

    print("\nKo igra prvi?")
    print("1. GREEN (X)")
    print("2. RED (O)")

    while True:
        try:
            first_input = input("Izaberite (1-2) [Default 1]: ")
            first_choice = int(first_input) if first_input.strip() else 1
            if first_choice == 1:
                game.current_player = Player.GREEN;
                break
            elif first_choice == 2:
                game.current_player = Player.RED;
                break
            else:
                print("Greška: Izaberite 1 ili 2!")
        except ValueError:
            print("Greška: Unesite validan broj!")

    if game.game_mode == GameMode.HUMAN_VS_COMPUTER:
        print("\nKoji igrač ste vi?")
        print("1. GREEN (X)")
        print("2. RED (O)")
        while True:
            try:
                h_in = input("Izaberite (1-2): ")
                if not h_in.strip(): continue
                h_c = int(h_in)
                if h_c == 1:
                    game.human_player = Player.GREEN;
                    break
                elif h_c == 2:
                    game.human_player = Player.RED;
                    break
                else:
                    print("Greška: Izaberite 1 ili 2!")
            except ValueError:
                print("Greška: Unesite validan broj!")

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
