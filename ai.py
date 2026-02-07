import random
import time
from typing import Tuple, List, Optional, Set, Dict, TYPE_CHECKING
from collections import defaultdict

if TYPE_CHECKING:
    from game import AtollGame

from enums import Player


def _calculate_chain_score(chains: List[int]) -> float:
    if not chains:
        return 0.0

    longest_chain = max(chains)
    return longest_chain * 10 + len(chains) * 5


def _calculate_victory_proximity_score(best_path: int, min_to_win: int, is_player: bool) -> float:
    if best_path >= min_to_win:
        return 5000.0 if is_player else -5000.0

    islands_to_win = min_to_win - best_path
    proximity_score = 200 * (min_to_win - islands_to_win) ** 2
    return proximity_score if is_player else -proximity_score


def _get_aspiration_window(current_depth: int, prev_score: float, window_size: int = 50) -> Tuple[float, float]:
    if current_depth > 1 and abs(prev_score) < 5000:
        return prev_score - window_size, prev_score + window_size
    return float('-inf'), float('inf')


def _get_tt_flag(eval_score: float, original_alpha: float, original_beta: float) -> str:
    if eval_score <= original_alpha:
        return 'UPPER'
    elif eval_score >= original_beta:
        return 'LOWER'
    else:
        return 'EXACT'


def _print_search_statistics(ai_player: Player, best_move: Tuple[int, int],
                             best_score: float, completed_depth: int, max_depth: int, elapsed: float):
    print(
        f"AI ({ai_player.value}) izabrao potez: {best_move} | ocena: {best_score:.1f} | dubina: {completed_depth}/{max_depth} | vreme: {elapsed:.2f}s")


class AtollAI:
    def __init__(self, game: 'AtollGame'):
        self.game = game

        self.directions = [(1, 0), (0, 1), (-1, 1), (-1, 0), (0, -1), (1, -1)]

        self._init_zobrist()
        self.transposition_table: Dict[int, Tuple[float, int, Optional[Tuple[int, int]], str]] = {}

        self._position_values: Dict[Tuple[int, int], float] = {}
        self._precompute_position_values()

        self.killer_moves: Dict[int, List[Tuple[int, int]]] = defaultdict(list)

        self.history_table: Dict[Tuple[Tuple[int, int], Player], int] = defaultdict(int)

        self._island_adjacent_positions: Dict[int, Set[Tuple[int, int]]] = {}
        self._precompute_island_adjacency()

        self.nodes_searched = 0
        self.pruning_count = 0
        self.tt_hits = 0

    def _init_zobrist(self):
        rng = random.Random(42)
        self.zobrist_table: Dict[Tuple[Tuple[int, int], Player], int] = {}

        for pos in self.game.valid_positions:
            for player in [Player.GREEN, Player.RED]:
                self.zobrist_table[(pos, player)] = rng.getrandbits(64)

        self._sync_hash()

    def _sync_hash(self):
        self.current_hash = 0
        for pos, player in self.game.board.items():
            if player != Player.EMPTY:
                self.current_hash ^= self.zobrist_table.get((pos, player), 0)

    def _precompute_position_values(self):
        for pos in self.game.valid_positions:
            if pos in self.game.island_positions:
                continue

            q, r = pos
            dist = (abs(q) + abs(r) + abs(-q - r)) / 2

            value = max(0, 10 - dist * 2)

            island_adj_count = 0
            for dq, dr in self.directions:
                neighbor = (q + dq, r + dr)
                if neighbor in self.game.island_positions:
                    island_adj_count += 1
                    value += 5

            if island_adj_count >= 2:
                value += 15

            self._position_values[pos] = value

    def _precompute_island_adjacency(self):
        for island_idx, (player, nodes) in enumerate(self.game.islands):
            adjacent = set()
            for pos in nodes:
                q, r = pos
                for dq, dr in self.directions:
                    neighbor = (q + dq, r + dr)
                    if (neighbor in self.game.valid_positions and
                            neighbor not in self.game.island_positions):
                        adjacent.add(neighbor)
            self._island_adjacent_positions[island_idx] = adjacent

    def _get_best_path_score_for_component(self, component: Set[Tuple[int, int]]) -> int:
        connected_island_indices = {
            self.game.island_map[pos]
            for pos in component
            if pos in self.game.island_map
        }
        if len(connected_island_indices) < 2:
            return len(connected_island_indices)

        best_score = 0
        indices_list = list(connected_island_indices)

        for i in range(len(indices_list)):
            for j in range(i + 1, len(indices_list)):
                idx1 = indices_list[i]
                idx2 = indices_list[j]

                total_islands = self.game.num_islands
                diff = abs(idx1 - idx2)
                path1_len = diff + 1
                path2_len = total_islands - diff + 1

                score = min(path1_len, path2_len)

                if score > best_score:
                    best_score = score

        return best_score

    def _count_adjacent_to_islands(self, player: Player, target_island_player: Player) -> int:
        count = 0
        player_positions = {pos for pos, p in self.game.board.items() if p == player}

        for island_idx, adjacent_positions in self._island_adjacent_positions.items():
            island_player = self.game.islands[island_idx][0]
            if island_player == target_island_player:
                count += len(player_positions & adjacent_positions)

        return count

    def _count_potential_connections(self, player: Player) -> int:
        return self._count_adjacent_to_islands(player, player)

    def _count_blocking_positions(self, player: Player, opponent: Player) -> int:
        return self._count_adjacent_to_islands(player, opponent)

    def _get_chain_lengths(self, player: Player) -> List[int]:
        components = self.game.get_connected_components(player)
        lengths = []

        for comp in components:
            chain_length = len([p for p in comp if p not in self.game.island_positions])
            if chain_length > 0:
                lengths.append(chain_length)

        return lengths

    def _analyze_components(self, components: List[Set[Tuple[int, int]]]) -> Tuple[int, Set[int]]:
        best_path = 0
        connected_islands = set()

        for comp in components:
            path_score = self._get_best_path_score_for_component(comp)
            if path_score > best_path:
                best_path = path_score

            for pos in comp:
                if pos in self.game.island_map:
                    connected_islands.add(self.game.island_map[pos])

        return best_path, connected_islands

    def _calculate_center_control(self, player: Player, opponent: Player) -> float:
        player_control = 0.0
        opponent_control = 0.0

        for pos, p in self.game.board.items():
            if pos not in self.game.island_positions:
                q, r = pos
                dist_from_center = (abs(q) + abs(r) + abs(-q - r)) / 2
                center_value = max(0, 5 - dist_from_center)

                if p == player:
                    player_control += center_value
                elif p == opponent:
                    opponent_control += center_value

        return (player_control - opponent_control) * 8

    def evaluate_state(self, player: Player) -> float:
        opponent = Player.RED if player == Player.GREEN else Player.GREEN
        min_to_win = self.game.min_islands_to_win

        player_components = self.game.get_connected_components(player)
        opponent_components = self.game.get_connected_components(opponent)

        player_best_path, player_connected_islands = self._analyze_components(player_components)
        opponent_best_path, opponent_connected_islands = self._analyze_components(opponent_components)

        score = (player_best_path - opponent_best_path) * 300

        score += _calculate_victory_proximity_score(player_best_path, min_to_win, True)
        score += _calculate_victory_proximity_score(opponent_best_path, min_to_win, False)

        score += (len(player_connected_islands) - len(opponent_connected_islands)) * 50

        score += (self._count_potential_connections(player) - self._count_potential_connections(opponent)) * 15
        score += (self._count_blocking_positions(player, opponent) - self._count_blocking_positions(opponent,
                                                                                                    player)) * 20

        score += _calculate_chain_score(self._get_chain_lengths(player))
        score -= _calculate_chain_score(self._get_chain_lengths(opponent))

        score += self._calculate_center_control(player, opponent)

        if len(opponent_components) > 1:
            score += (len(opponent_components) - 1) * 25

        player_stones = sum(p == player for p in self.game.board.values())
        opponent_stones = sum(p == opponent for p in self.game.board.values())
        score += (player_stones - opponent_stones) * 5

        return score

    def _order_moves(self, moves: List[Tuple[int, int]], player: Player,
                     tt_best_move: Optional[Tuple[int, int]] = None,
                     depth_level: int = 0) -> List[Tuple[int, int]]:
        if not moves:
            return []

        move_scores = []
        killer_set = set(self.killer_moves.get(depth_level, []))

        for move in moves:
            score = 0.0

            if move == tt_best_move:
                score += 100000

            elif move in killer_set:
                score += 50000

            history_score = self.history_table.get((move, player), 0)
            score += history_score

            static_value = self._position_values.get(move, 0)
            score += static_value

            q, r = move
            for dq, dr in self.directions:
                neighbor = (q + dq, r + dr)
                if neighbor in self.game.island_positions:
                    score += 100

            move_scores.append((move, score))

        move_scores.sort(key=lambda x: x[1], reverse=True)
        return [move for move, _ in move_scores]

    def _update_killer_move(self, move: Tuple[int, int], depth_level: int):
        if move not in self.killer_moves[depth_level]:
            self.killer_moves[depth_level].insert(0, move)
            if len(self.killer_moves[depth_level]) > 2:
                self.killer_moves[depth_level].pop()

    def _update_history(self, move: Tuple[int, int], player: Player, depth: int):
        key = (move, player)
        bonus = depth ** 2
        self.history_table[key] += bonus

    def _make_move_fast(self, pos: Tuple[int, int], player: Player):
        self.game.board[pos] = player
        self.current_hash ^= self.zobrist_table.get((pos, player), 0)

    def _undo_move_fast(self, pos: Tuple[int, int], player: Player):
        self.current_hash ^= self.zobrist_table.get((pos, player), 0)
        self.game.board[pos] = Player.EMPTY

    def _check_victory(self, player: Player) -> bool:
        return self.game.check_victory(player)

    def _check_transposition_table(self, depth: int, alpha: float, beta: float) -> Optional[
        Tuple[Optional[Tuple[int, int]], float]]:
        tt_entry = self.transposition_table.get(self.current_hash)
        if tt_entry is None:
            return None

        tt_score, tt_depth, tt_best_move, tt_flag = tt_entry
        self.tt_hits += 1

        if tt_depth >= depth and (
                tt_flag == 'EXACT'
                or (tt_flag == 'LOWER' and tt_score >= beta)
                or (tt_flag == 'UPPER' and tt_score <= alpha)
        ):
            return tt_best_move, tt_score

        return None

    def _check_terminal_state(self, depth: int, ai_player: Player, opponent: Player,
                              available_moves: List[Tuple[int, int]]) -> Optional[
        Tuple[Optional[Tuple[int, int]], float]]:
        if self._check_victory(ai_player):
            return None, 10000.0 + depth

        if self._check_victory(opponent):
            return None, -10000.0 - depth

        if not available_moves:
            return None, 0.0

        return (None, self.evaluate_state(ai_player)) if depth == 0 else None

    def _store_tt_entry(self, eval_score: float, depth: int, best_move: Optional[Tuple[int, int]],
                        original_alpha: float, original_beta: float):
        flag = _get_tt_flag(eval_score, original_alpha, original_beta)
        self.transposition_table[self.current_hash] = (eval_score, depth, best_move, flag)

    def _search_maximizing(self, ordered_moves: List[Tuple[int, int]], depth: int,
                           alpha: float, beta: float, ai_player: Player,
                           root_depth: int, current_depth_level: int) -> Tuple[Optional[Tuple[int, int]], float, float]:
        max_eval = float('-inf')
        best_move = ordered_moves[0] if ordered_moves else None

        for move in ordered_moves:
            self._make_move_fast(move, ai_player)
            _, eval_score = self.minimax(depth - 1, alpha, beta, False, ai_player, root_depth)
            self._undo_move_fast(move, ai_player)

            if eval_score > max_eval:
                max_eval = eval_score
                best_move = move

            alpha = max(alpha, eval_score)
            if beta <= alpha:
                self.pruning_count += 1
                self._update_killer_move(move, current_depth_level)
                self._update_history(move, ai_player, depth)
                break

        return best_move, max_eval, alpha

    def _search_minimizing(self, ordered_moves: List[Tuple[int, int]], depth: int,
                           alpha: float, beta: float, ai_player: Player, opponent: Player,
                           root_depth: int, current_depth_level: int) -> Tuple[Optional[Tuple[int, int]], float, float]:
        min_eval = float('inf')
        best_move = ordered_moves[0] if ordered_moves else None

        for move in ordered_moves:
            self._make_move_fast(move, opponent)
            _, eval_score = self.minimax(depth - 1, alpha, beta, True, ai_player, root_depth)
            self._undo_move_fast(move, opponent)

            if eval_score < min_eval:
                min_eval = eval_score
                best_move = move

            beta = min(beta, eval_score)
            if beta <= alpha:
                self.pruning_count += 1
                self._update_killer_move(move, current_depth_level)
                self._update_history(move, opponent, depth)
                break

        return best_move, min_eval, beta

    def minimax(self, depth: int, alpha: float, beta: float,
                maximizing_player: bool, ai_player: Player,
                root_depth: int = 0) -> Tuple[Optional[Tuple[int, int]], float]:
        self.nodes_searched += 1

        tt_result = self._check_transposition_table(depth, alpha, beta)
        if tt_result is not None:
            return tt_result

        opponent = Player.RED if ai_player == Player.GREEN else Player.GREEN
        current_player = ai_player if maximizing_player else opponent
        current_depth_level = root_depth - depth

        available_moves = self.game.get_available_moves()
        terminal_result = self._check_terminal_state(depth, ai_player, opponent, available_moves)
        if terminal_result is not None:
            return terminal_result

        tt_entry = self.transposition_table.get(self.current_hash)
        tt_best_move = tt_entry[2] if tt_entry is not None else None

        ordered_moves = self._order_moves(available_moves, current_player, tt_best_move, current_depth_level)

        original_alpha = alpha
        original_beta = beta

        if maximizing_player:
            best_move, eval_score, _ = self._search_maximizing(
                ordered_moves, depth, alpha, beta, ai_player, root_depth, current_depth_level
            )
        else:
            best_move, eval_score, _ = self._search_minimizing(
                ordered_moves, depth, alpha, beta, ai_player, opponent, root_depth, current_depth_level
            )

        self._store_tt_entry(eval_score, depth, best_move, original_alpha, original_beta)

        return best_move, eval_score

    def _initialize_search_state(self):
        self.nodes_searched = 0
        self.pruning_count = 0
        self.tt_hits = 0

        if len(self.transposition_table) > 100000:
            self.transposition_table.clear()

        self.killer_moves.clear()

        for key in list(self.history_table.keys()):
            self.history_table[key] //= 2
            if self.history_table[key] == 0:
                del self.history_table[key]

    def _search_with_aspiration_window(self, current_depth: int, alpha: float, beta: float,
                                       ai_player: Player) -> Tuple[Optional[Tuple[int, int]], float]:
        move, score = self.minimax(
            depth=current_depth,
            alpha=alpha,
            beta=beta,
            maximizing_player=True,
            ai_player=ai_player,
            root_depth=current_depth
        )

        if score <= alpha or score >= beta:
            move, score = self.minimax(
                depth=current_depth,
                alpha=float('-inf'),
                beta=float('inf'),
                maximizing_player=True,
                ai_player=ai_player,
                root_depth=current_depth
            )

        return move, score

    def get_best_move(self, depth: int = 4, time_limit: float = 10.0) -> Optional[Tuple[int, int]]:
        self._sync_hash()
        ai_player = self.game.current_player
        start_time = time.time()

        self._initialize_search_state()

        best_move = None
        best_score = float('-inf')
        completed_depth = 0
        prev_score = 0

        for current_depth in range(1, depth + 1):
            elapsed = time.time() - start_time
            if elapsed >= time_limit:
                print(f"  Vreme isteklo na dubini {current_depth}")
                break

            alpha, beta = _get_aspiration_window(current_depth, prev_score)

            move, score = self._search_with_aspiration_window(current_depth, alpha, beta, ai_player)

            if move is not None:
                best_move = move
                best_score = score
                prev_score = score
                completed_depth = current_depth

            if best_score >= 9000:
                print(f"  Pronađen pobednički potez na dubini {current_depth}!")
                break

        elapsed = time.time() - start_time
        if best_move:
            _print_search_statistics(ai_player, best_move, best_score, completed_depth, depth, elapsed)

        return best_move

    def get_move_evaluation(self, move: Tuple[int, int], player: Player,
                            depth: int = 3) -> float:
        self._sync_hash()

        self._make_move_fast(move, player)

        _, score = self.minimax(
            depth=depth,
            alpha=float('-inf'),
            beta=float('inf'),
            maximizing_player=(player == self.game.current_player),
            ai_player=self.game.current_player,
            root_depth=depth
        )

        self._undo_move_fast(move, player)

        return score

    def suggest_top_moves(self, n: int = 5, depth: int = 3) -> List[Tuple[Tuple[int, int], float]]:
        moves = self.game.get_available_moves()
        player = self.game.current_player

        evaluations = []
        for move in moves:
            score = self.get_move_evaluation(move, player, depth)
            evaluations.append((move, score))

        evaluations.sort(key=lambda x: x[1], reverse=True)

        return evaluations[:n]
