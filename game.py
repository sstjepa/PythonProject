from typing import Tuple, List, Set

from enums import Player, GameMode, AIDifficulty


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
        self.ai_difficulty = AIDifficulty.MEDIUM
        self.game_over = False
        self.winner = None

        self.directions = [(1, 0), (0, 1), (-1, 1), (-1, 0), (0, -1), (1, -1)]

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

        island_len = self.island_length
        colors = [Player.RED, Player.GREEN]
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

    def get_connected_components(self, player: Player) -> List[Set[Tuple[int, int]]]:
        player_nodes = [pos for pos, p in self.board.items() if p == player]
        if not player_nodes:
            return []

        visited = set()
        components = []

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
                for dq, dr in self.directions:
                    neighbor = (cq + dq, cr + dr)
                    if neighbor in self.board and self.board[neighbor] == player and neighbor not in visited:
                        visited.add(neighbor)
                        stack.append(neighbor)

            components.append(component)

        return components

    def check_victory(self, player: Player) -> bool:
        components = self.get_connected_components(player)

        for comp in components:
            connected_island_indices = sorted(list({
                self.island_map[pos] for pos in comp if pos in self.island_map
            }))

            if len(connected_island_indices) >= 2:
                gaps = []
                for i in range(1, len(connected_island_indices)):
                    gaps.append(connected_island_indices[i] - connected_island_indices[i - 1])

                gaps.append(self.num_islands - connected_island_indices[-1] + connected_island_indices[0])

                max_gap = max(gaps)
                score = self.num_islands - max_gap + 1

                if score >= self.min_islands_to_win:
                    return True

        return False

    def _check_path_score(self, idx1: int, idx2: int) -> bool:
        total_islands = self.num_islands
        diff = abs(idx1 - idx2)

        path1_len = diff + 1
        path2_len = total_islands - diff + 1

        score = min(path1_len, path2_len)

        return score >= self.min_islands_to_win
