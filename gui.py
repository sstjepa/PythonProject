import pygame
import math
import sys
from typing import Tuple, Optional

from constants import (
    WINDOW_WIDTH, WINDOW_HEIGHT, BOARD_CENTER_X, BOARD_CENTER_Y,
    BLACK, WHITE, LIGHT_GRAY, DARK_GRAY, GREEN, RED, BLUE, CREAM, PURPLE, GOLD
)
from enums import Player, GameMode
from game import AtollGame
from ai import AtollAI


def _draw_hexagon(surface, x: float, y: float, radius: float, color, width: int = 0):
    points = []
    for i in range(6):
        angle = math.radians(60 * i)
        px = x + radius * math.cos(angle)
        py = y + radius * math.sin(angle)
        points.append((px, py))
    pygame.draw.polygon(surface, color, points, width)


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
        self.ai = AtollAI(game)
        self.selected_hex = None
        self.hex_positions = {}

        self._calculate_hex_size()
        self._calculate_hex_positions()

    def _calculate_hex_size(self):
        n = self.game.n

        max_coord = n

        available_width = WINDOW_WIDTH - 200
        available_height = WINDOW_HEIGHT - 350

        max_spacing_for_width = available_width / (2 * max_coord * 1.5)
        max_spacing_for_height = available_height / (2 * max_coord * math.sqrt(3))

        self.hex_spacing = min(max_spacing_for_width, max_spacing_for_height)

        self.hex_radius = self.hex_spacing / 1.35

        min_radius = 15
        max_radius = 35

        if self.hex_radius < min_radius:
            self.hex_radius = min_radius
            self.hex_spacing = self.hex_radius * 1.35
        elif self.hex_radius > max_radius:
            self.hex_radius = max_radius
            self.hex_spacing = self.hex_radius * 1.35

    def _calculate_hex_positions(self):
        self.hex_positions = {}
        for (q, r) in self.game.valid_positions:
            x, y = self._hex_to_pixel(q, r)
            self.hex_positions[(q, r)] = (x, y)

    def _hex_to_pixel(self, q: int, r: int) -> Tuple[float, float]:
        x = BOARD_CENTER_X + self.hex_spacing * 1.5 * q
        y = BOARD_CENTER_Y + self.hex_spacing * math.sqrt(3) * (r + q / 2.0)
        return x, y

    def _pixel_to_hex(self, px: int, py: int) -> Optional[Tuple[int, int]]:
        min_dist = float('inf')
        closest_hex = None
        for (q, r), (hx, hy) in self.hex_positions.items():
            dist = math.sqrt((px - hx) ** 2 + (py - hy) ** 2)
            if dist < min_dist and dist < self.hex_radius * 1.2:
                min_dist = dist
                closest_hex = (q, r)
        return closest_hex

    def _draw_stone(self, surface, x: float, y: float, player: Player):
        if player == Player.GREEN:
            color = GREEN
            shadow_color = (20, 80, 20)
        elif player == Player.RED:
            color = RED
            shadow_color = (150, 10, 30)
        else:
            return
        stone_radius = int(self.hex_radius * 0.7)
        pygame.draw.circle(surface, shadow_color, (int(x + 2), int(y + 2)), stone_radius)
        pygame.draw.circle(surface, color, (int(x), int(y)), stone_radius)
        pygame.draw.circle(surface, BLACK, (int(x), int(y)), stone_radius, 2)

    def _draw_labels(self):
        inner_hexes = [pos for pos in self.game.valid_positions if pos not in self.game.island_positions]
        if not inner_hexes:
            return

        all_ys = [self.hex_positions[pos][1] for pos in inner_hexes]

        global_top_y = min(all_ys)
        global_bottom_y = max(all_ys)

        label_margin = self.hex_spacing * 2.5

        qs = sorted(list({q for q, r in inner_hexes}))
        letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

        for i, q in enumerate(qs):
            col_hexes = [pos for pos in inner_hexes if pos[0] == q]
            if not col_hexes: continue

            x_pos = self.hex_positions[col_hexes[0]][0]

            letter = letters[i % 26]
            label = self.label_font.render(letter, True, BLACK)

            self.screen.blit(label, (x_pos - label.get_width() // 2, global_top_y - label_margin))
            self.screen.blit(label, (x_pos - label.get_width() // 2, global_bottom_y + label_margin * 0.8))

        s_groups = {}
        for (q, r) in inner_hexes:
            s = q + r
            if s not in s_groups:
                s_groups[s] = []
            s_groups[s].append((q, r))

        sorted_s = sorted(s_groups.keys(),
                          key=lambda k: sum(self.hex_positions[p][1] for p in s_groups[k]) / len(s_groups[k]))

        n = self.game.n

        for i, s in enumerate(sorted_s):
            row_num = i + 1
            diag_hexes = s_groups[s]

            diag_hexes.sort(key=lambda p: self.hex_positions[p][0])

            leftmost_hex = diag_hexes[0]
            rightmost_hex = diag_hexes[-1]

            left_hex_x, left_hex_y = self.hex_positions[leftmost_hex]
            right_hex_x, right_hex_y = self.hex_positions[rightmost_hex]

            offset_y = self.hex_radius * 0.3

            label = self.label_font.render(str(row_num), True, BLACK)

            if row_num <= n:
                self.screen.blit(label, (left_hex_x - label_margin, left_hex_y - label.get_height() // 2 - offset_y))

            if row_num >= n:
                self.screen.blit(label, (right_hex_x + label_margin, right_hex_y - label.get_height() // 2 - offset_y))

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

            _draw_hexagon(self.screen, x, y, self.hex_radius, fill)
            _draw_hexagon(self.screen, x, y, self.hex_radius, border, w)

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
        inner_hexes = [pos for pos in self.game.valid_positions if pos not in self.game.island_positions]
        if not inner_hexes:
            return "?"

        qs = sorted(list({q_val for q_val, r_val in inner_hexes}))

        if q not in qs:
            return "?"
        col_index = qs.index(q)
        letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
        col_letter = letters[col_index % 26]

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

        if hex_pos:
            q, r = hex_pos
            field_label = self._get_field_label(q, r)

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
            print(
                f"Klik na poziciju: (q={q}, r={r}) | Polje: {field_label} | Status: {status} | Validan potez: {valid_text}")
        else:
            print("Klik van table")

        if hex_pos and self.game.is_valid_move(hex_pos[0], hex_pos[1]):
            move_success = self.game.make_move(hex_pos[0], hex_pos[1])
            if move_success:
                self.selected_hex = None
            return move_success

        if hex_pos and hex_pos not in self.game.island_positions:
            self.selected_hex = hex_pos
        else:
            self.selected_hex = None

        return False

    def _is_human_turn(self) -> bool:
        if self.game.game_mode == GameMode.HUMAN_VS_HUMAN:
            return True
        return self.game.current_player == self.game.human_player

    def _handle_mouse_click(self, pos: Tuple[int, int]):
        if self._is_human_turn():
            self.handle_click(pos)

    def _reset_game(self) -> bool:
        n_save = self.game.n
        mode_save = self.game.game_mode
        human_save = self.game.human_player
        difficulty_save = self.game.ai_difficulty
        current_player_save = self.game.current_player

        self.game = AtollGame(n_save)
        self.game.game_mode = mode_save
        self.game.human_player = human_save
        self.game.ai_difficulty = difficulty_save
        self.game.current_player = current_player_save

        self.ai = AtollAI(self.game)
        self._calculate_hex_positions()
        self.selected_hex = None
        return True

    def _handle_keyboard_input(self, key: int) -> bool:
        if key == pygame.K_ESCAPE:
            return False
        elif key == pygame.K_r:
            self._reset_game()
        return True

    def _process_events(self) -> bool:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self._handle_mouse_click(event.pos)
            elif event.type == pygame.KEYDOWN:
                if not self._handle_keyboard_input(event.key):
                    return False
        return True

    def _is_ai_turn(self) -> bool:
        return (self.game.game_mode == GameMode.HUMAN_VS_COMPUTER and
                not self.game.game_over and
                self.game.current_player != self.game.human_player)

    def _execute_ai_move(self):
        difficulty = self.game.ai_difficulty
        if ai_move := self.ai.get_best_move(
                depth=difficulty.depth, time_limit=difficulty.time_limit
        ):
            q, r = ai_move
            self.game.make_move(q, r)

    def _update_ai_state(self, current_time: int, ai_move_pending: bool,
                         ai_move_time: int, ai_move_delay: int) -> Tuple[bool, int]:
        if not self._is_ai_turn():
            return ai_move_pending, ai_move_time

        if not ai_move_pending:
            return True, current_time + ai_move_delay
        elif current_time >= ai_move_time:
            self._execute_ai_move()
            return False, ai_move_time
        return ai_move_pending, ai_move_time

    def run(self):
        running = True
        ai_move_delay = 500
        ai_move_pending = False
        ai_move_time = 0

        while running:
            current_time = pygame.time.get_ticks()

            if not self._process_events():
                running = False
                continue

            ai_move_pending, ai_move_time = self._update_ai_state(
                current_time, ai_move_pending, ai_move_time, ai_move_delay
            )

            self.draw_board()
            self.clock.tick(60)

        pygame.quit()
        sys.exit()
