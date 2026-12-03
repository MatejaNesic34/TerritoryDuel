from collections import deque
import random

NEUTRAL = 0
P1 = 1
P2 = 2

DEFAULT_PALETTE = [
    "#E96F50", "#F4CA58", "#A7D36A", "#9671C4", "#F39C4A",
    "#3BB4C1", "#4C78DB", "#E06BB0", "#5CC28B", "#E6677B",
    "#7D8CE8", "#C8B84E", "#4BA39B", "#B565A7", "#8D99AE"
]

DIRS = [(-1, 0), (1, 0), (0, -1), (0, 1)]


class GameState:
    def __init__(self, n, k, board, current_player=P1, palette=None):
        self.n = n
        self.k = k
        self.board = board  # matrica N x N: [color_idx, owner] (0=neutralno, 1=P1, 2=P2)
        self.current_player = current_player
        self.palette = palette if palette is not None else DEFAULT_PALETTE[:k]


def validate_params(n, k):
    return isinstance(n, int) and 2 <= n <= 30 and isinstance(k, int) and 2 <= k <= 15


def create_initial_state(n, k, first_player=P1, seed=None):
    if not validate_params(n, k):
        raise ValueError("N mora biti između 2 i 30, a K između 2 i 15.")

    rng = random.Random(seed)
    board = [[[rng.randrange(k), NEUTRAL] for _ in range(n)] for _ in range(n)]
    board[0][0][1] = P1
    board[n - 1][n - 1][1] = P2
    return GameState(n=n, k=k, board=board, current_player=first_player)


def get_region(state, player):
    return {
        (r, c)
        for r in range(state.n)
        for c in range(state.n)
        if state.board[r][c][1] == player
    }


def get_region_color(state, player):
    for r in range(state.n):
        for c in range(state.n):
            if state.board[r][c][1] == player:
                return state.board[r][c][0]
    return None


def get_newly_captured_neutral(state, player, chosen_color):
    region = get_region(state, player)
    visited = set(region)
    newly_captured = set()
    queue = deque(region)

    while queue:
        r, c = queue.popleft()
        for dr, dc in DIRS:
            nr, nc = r + dr, c + dc
            if 0 <= nr < state.n and 0 <= nc < state.n and (nr, nc) not in visited:
                visited.add((nr, nc))
                cell_color, owner = state.board[nr][nc]
                if owner == NEUTRAL and cell_color == chosen_color:
                    newly_captured.add((nr, nc))
                    queue.append((nr, nc))

    return newly_captured


def can_capture_opponent_region(state, player, chosen_color):
    opponent = P2 if player == P1 else P1
    opp_region = get_region(state, opponent)
    if not opp_region:
        return False

    opp_color = get_region_color(state, opponent)
    if chosen_color != opp_color:
        return False

    player_region = get_region(state, player)
    for r, c in player_region:
        for dr, dc in DIRS:
            if (r + dr, c + dc) in opp_region:
                return True
    return False


def get_legal_moves(state, player=None):
    if player is None:
        player = state.current_player

    own_color = get_region_color(state, player)
    legal = []
    for color_idx in range(state.k):
        if color_idx == own_color:
            continue
        gained = get_newly_captured_neutral(state, player, color_idx)
        if len(gained) > 0 or can_capture_opponent_region(state, player, color_idx):
            legal.append(color_idx)
    return legal


def is_valid_move(state, chosen_color, player=None):
    if player is None:
        player = state.current_player
    return isinstance(chosen_color, int) and chosen_color in get_legal_moves(state, player)


def apply_move(state, chosen_color, player=None):
    """
    Primjenjuje dozvoljeni potez na stanje igre i mijenja igrača na potezu
    ako partija nije završena. Vraća True ako je potez uspješno odigran.
    """
    if player is None:
        player = state.current_player

    if not is_valid_move(state, chosen_color, player):
        return False

    opponent = P2 if player == P1 else P1
    opp_region = get_region(state, opponent)
    newly_neutral = get_newly_captured_neutral(state, player, chosen_color)
    capture_opp = can_capture_opponent_region(state, player, chosen_color)

    if capture_opp:
        for r, c in opp_region:
            state.board[r][c][1] = player

    for r, c in newly_neutral:
        state.board[r][c][1] = player

    updated_region = get_region(state, player)
    for r, c in updated_region:
        state.board[r][c][0] = chosen_color

    game_over, _ = check_game_over(state)
    if not game_over:
        state.current_player = opponent

    return True


def check_game_over(state):
    p1_region = get_region(state, P1)
    p2_region = get_region(state, P2)

    if len(p2_region) == 0:
        return True, P1
    if len(p1_region) == 0:
        return True, P2

    legal = get_legal_moves(state, state.current_player)
    if len(legal) == 0:
        if len(p1_region) > len(p2_region):
            return True, P1
        if len(p2_region) > len(p1_region):
            return True, P2
        return True, None

    return False, None