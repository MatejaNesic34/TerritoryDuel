from collections import deque
import copy
import json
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

    def clone(self):
        return GameState(
            n=self.n,
            k=self.k,
            board=copy.deepcopy(self.board),
            current_player=self.current_player,
            palette=list(self.palette),
        )


def validate_params(n, k):
    return (
        not isinstance(n, bool)
        and isinstance(n, int)
        and 2 <= n <= 30
        and not isinstance(k, bool)
        and isinstance(k, int)
        and 2 <= k <= 15
    )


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
    if isinstance(chosen_color, bool) or not isinstance(chosen_color, int):
        return False
    if not (0 <= chosen_color < state.k):
        return False
    return chosen_color in get_legal_moves(state, player)


def apply_move(state, chosen_color, player=None):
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


def get_next_states(state, player=None):
    """Vraća listu parova (color_idx, next_state) za sve dozvoljene poteze."""
    if player is None:
        player = state.current_player

    next_states = []
    for color_idx in get_legal_moves(state, player):
        next_state = state.clone()
        if apply_move(next_state, color_idx, player):
            next_states.append((color_idx, next_state))
    return next_states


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


def state_to_dict(state):
    p1_cells = sorted([r, c] for r, c in get_region(state, P1))
    p2_cells = sorted([r, c] for r, c in get_region(state, P2))
    palette_map = {
        str(idx): state.palette[idx]
        for idx in range(state.k)
    }
    return {
        "n": state.n,
        "k": state.k,
        "palette": palette_map,
        "board": [
            [[int(cell[0]), int(cell[1])] for cell in row]
            for row in state.board
        ],
        "captured_cells": {
            "P1": p1_cells,
            "P2": p2_cells,
        },
        "current_player": int(state.current_player),
    }


def validate_loaded_data(data):
    if not isinstance(data, dict):
        raise ValueError("JSON sadržaj mora biti objekat.")

    for key in ("n", "k", "palette", "board", "current_player"):
        if key not in data:
            raise ValueError(f"Nedostaje obavezno polje u JSON-u: '{key}'.")

    n = data["n"]
    k = data["k"]
    if not validate_params(n, k):
        raise ValueError("Neispravne dimenzije n (2-30) ili broj boja k (2-15).")

    current_player = data["current_player"]
    if isinstance(current_player, bool) or current_player not in (P1, P2):
        raise ValueError("Neispravan igrač na potezu ('current_player' mora biti 1 ili 2).")

    palette_raw = data["palette"]
    palette = []
    if isinstance(palette_raw, dict):
        for idx in range(k):
            key_str = str(idx)
            if key_str not in palette_raw:
                raise ValueError(f"Nedostaje boja '{key_str}' u paleti.")
            hex_val = palette_raw[key_str]
            if not isinstance(hex_val, str) or not hex_val.strip():
                raise ValueError(f"Neispravna HEX vrednost boje za indeks {idx}.")
            palette.append(hex_val.strip())
    elif isinstance(palette_raw, list):
        if len(palette_raw) < k:
            raise ValueError("Lista boja u paleti ima manje elemenata od k.")
        for idx in range(k):
            hex_val = palette_raw[idx]
            if not isinstance(hex_val, str) or not hex_val.strip():
                raise ValueError(f"Neispravna HEX vrednost boje za indeks {idx}.")
            palette.append(hex_val.strip())
    else:
        raise ValueError("Polje 'palette' mora biti objekat ili lista.")

    board_raw = data["board"]
    if not isinstance(board_raw, list) or len(board_raw) != n:
        raise ValueError("Dimenzija redova table u JSON-u ne odgovara parametru n.")

    board = []
    for r in range(n):
        row = board_raw[r]
        if not isinstance(row, list) or len(row) != n:
            raise ValueError(f"Red {r} na tabli nema očekivanu dužinu {n}.")
        new_row = []
        for c in range(n):
            cell = row[c]
            if not isinstance(cell, list) or len(cell) != 2:
                raise ValueError(f"Polje ({r}, {c}) mora imati format [color_idx, owner].")
            color_idx, owner = cell[0], cell[1]
            if (
                isinstance(color_idx, bool)
                or not isinstance(color_idx, int)
                or not (0 <= color_idx < k)
            ):
                raise ValueError(f"Neispravna boja polja ({r}, {c}).")
            if (
                isinstance(owner, bool)
                or not isinstance(owner, int)
                or owner not in (NEUTRAL, P1, P2)
            ):
                raise ValueError(f"Neispravan vlasnik polja ({r}, {c}).")
            new_row.append([color_idx, owner])
        board.append(new_row)

    if "captured_cells" in data and data["captured_cells"] is not None:
        cap = data["captured_cells"]
        if not isinstance(cap, dict):
            raise ValueError("Polje 'captured_cells' mora biti objekat.")
        for player_key, player_id in (("P1", P1), ("P2", P2)):
            if player_key in cap:
                coords = cap[player_key]
                if not isinstance(coords, list):
                    raise ValueError(f"Polje 'captured_cells.{player_key}' mora biti lista.")
                expected = sorted([r, c] for r in range(n) for c in range(n) if board[r][c][1] == player_id)
                normalized = []
                for item in coords:
                    if (
                        not isinstance(item, list)
                        or len(item) != 2
                        or isinstance(item[0], bool)
                        or isinstance(item[1], bool)
                        or not isinstance(item[0], int)
                        or not isinstance(item[1], int)
                    ):
                        raise ValueError(f"Neispravne koordinate u 'captured_cells.{player_key}'.")
                    normalized.append([item[0], item[1]])
                if sorted(normalized) != expected:
                    raise ValueError(f"Osvojena polja za {player_key} ne odgovaraju stanju table.")

    return GameState(n=n, k=k, board=board, current_player=current_player, palette=palette)


def save_state_to_json(state, filepath):
    payload = state_to_dict(state)
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
    return payload


def load_state_from_json(filepath):
    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)
    return validate_loaded_data(data)