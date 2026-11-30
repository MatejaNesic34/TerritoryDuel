import tkinter as tk
from tkinter import messagebox

from gamelogic import (
    P1, P2,
    check_game_over,
    create_initial_state,
    get_legal_moves,
    get_region,
    is_valid_move,
    validate_params,
)

FONT_FAMILY = "Segoe UI"


def make_window_icon(size=32):
    icon = tk.PhotoImage(width=size, height=size)
    icon.put("#1E293B", to=(0, 0, size, size))
    icon.put("#F8FAFC", to=(2, 2, size - 2, size - 2))

    mid = size // 2
    icon.put("#E96F50", to=(4, 4, mid - 1, mid - 1))
    icon.put("#3BB4C1", to=(mid + 1, 4, size - 4, mid - 1))
    icon.put("#A7D36A", to=(4, mid + 1, mid - 1, size - 4))
    icon.put("#4C78DB", to=(mid + 1, mid + 1, size - 4, size - 4))

    icon.put("#111827", to=(8, 8, 12, 12))
    icon.put("#FFFFFF", to=(size - 12, size - 12, size - 8, size - 8))
    return icon


def best_text_color(hex_color):
    hex_clean = hex_color.lstrip("#")
    r = int(hex_clean[0:2], 16)
    g = int(hex_clean[2:4], 16)
    b = int(hex_clean[4:6], 16)
    luminance = (0.299 * r + 0.587 * g + 0.114 * b) / 255
    return "#111827" if luminance > 0.55 else "#FFFFFF"


class TerritoryDuelGUI:
    def __init__(self, root, state, first_actor):
        self.root = root
        self.state = state
        self.first_actor = first_actor
        self.is_fullscreen = False

        self.root.title("Territory Duel — Borba za teritoriju (Faza I)")
        self.root.configure(bg="#F1F5F9")

        self.icon_img = tk.PhotoImage(file="assets/icon.png")
        self.root.iconphoto(False, self.icon_img)

        self.color_buttons = {}
        self._build_ui()

        self.root.bind("<F11>", self.toggle_fullscreen)
        self.root.bind("<Escape>", self.exit_fullscreen)

        w, h = 760, 720
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = max(0, (sw - w) // 2)
        y = max(0, (sh - h) // 2)
        self.root.geometry(f"{w}x{h}+{x}+{y}")

        self.canvas.bind("<Configure>", self.on_canvas_resize)
        self.refresh_ui()

    def _build_ui(self):
        board_card = tk.Frame(
            self.root,
            bg="#FFFFFF",
            padx=10,
            pady=10,
            highlightbackground="#CBD5E1",
            highlightthickness=1,
        )
        board_card.pack(fill=tk.BOTH, expand=True, padx=14, pady=(12, 6))

        self.canvas = tk.Canvas(
            board_card,
            bg="#FFFFFF",
            highlightthickness=1,
            highlightbackground="#CBD5E1",
        )
        self.canvas.pack(fill=tk.BOTH, expand=True)

        palette_card = tk.LabelFrame(
            self.root,
            text=" Izbor boje (potez) ",
            font=(FONT_FAMILY, 10, "bold"),
            fg="#1E293B",
            bg="#FFFFFF",
            padx=12,
            pady=8,
            highlightbackground="#CBD5E1",
            highlightthickness=1,
        )
        palette_card.pack(fill=tk.X, padx=14, pady=6)

        buttons_row = tk.Frame(palette_card, bg="#FFFFFF")
        buttons_row.pack()

        for color_idx in range(self.state.k):
            hex_color = self.state.palette[color_idx]
            fg_color = best_text_color(hex_color)
            btn = tk.Button(
                buttons_row,
                text=str(color_idx),
                bg=hex_color,
                fg=fg_color,
                activebackground=hex_color,
                activeforeground=fg_color,
                width=4,
                height=2,
                relief=tk.RAISED,
                bd=2,
                cursor="hand2",
                font=(FONT_FAMILY, 10, "bold"),
                command=lambda c=color_idx: self.on_color_selected(c),
            )
            btn.pack(side=tk.LEFT, padx=3, pady=2)
            self.color_buttons[color_idx] = btn

        bottom_bar = tk.Frame(self.root, bg="#F1F5F9", padx=14, pady=(2, 12))
        bottom_bar.pack(fill=tk.X)

        self.status_label = tk.Label(
            bottom_bar,
            text="",
            font=(FONT_FAMILY, 9),
            fg="#334155",
            bg="#F1F5F9",
        )
        self.status_label.pack(side=tk.LEFT)

        tk.Button(
            bottom_bar,
            text="Nova igra",
            font=(FONT_FAMILY, 9, "bold"),
            bg="#1E293B",
            fg="#FFFFFF",
            activebackground="#334155",
            activeforeground="#FFFFFF",
            relief=tk.FLAT,
            padx=10,
            pady=4,
            cursor="hand2",
            command=self.open_settings,
        ).pack(side=tk.RIGHT, padx=(6, 0))

        self.fs_btn = tk.Button(
            bottom_bar,
            text="Fullscreen (F11)",
            font=(FONT_FAMILY, 9, "bold"),
            bg="#2563EB",
            fg="#FFFFFF",
            activebackground="#1D4ED8",
            activeforeground="#FFFFFF",
            relief=tk.FLAT,
            padx=10,
            pady=4,
            cursor="hand2",
            command=self.toggle_fullscreen,
        )
        self.fs_btn.pack(side=tk.RIGHT)

    def set_fullscreen(self, enable):
        self.is_fullscreen = enable
        self.root.attributes("-fullscreen", enable)
        self.fs_btn.config(text="Prozor (Esc)" if enable else "Fullscreen (F11)")
        self.root.update_idletasks()
        self.draw_board()

    def toggle_fullscreen(self, event=None):
        self.set_fullscreen(not self.is_fullscreen)

    def exit_fullscreen(self, event=None):
        if self.is_fullscreen:
            self.set_fullscreen(False)

    def on_canvas_resize(self, event=None):
        self.draw_board()

    def open_settings(self):
        self.root.destroy()
        launch_setup_window()

    def draw_board(self):
        self.canvas.delete("all")
        cw = self.canvas.winfo_width()
        ch = self.canvas.winfo_height()
        if cw <= 1 or ch <= 1:
            return

        n = self.state.n
        board_px = min(cw, ch) - 16
        if board_px < 40:
            board_px = 40

        cell_size = board_px / n
        offset_x = (cw - board_px) / 2
        offset_y = (ch - board_px) / 2
        gap_width = 1 if n > 14 else 2

        for r in range(n):
            for c in range(n):
                color_idx, owner = self.state.board[r][c]
                fill_color = self.state.palette[color_idx]

                x1 = offset_x + c * cell_size
                y1 = offset_y + r * cell_size
                x2 = x1 + cell_size
                y2 = y1 + cell_size

                self.canvas.create_rectangle(
                    x1, y1, x2, y2,
                    fill=fill_color,
                    outline="#FFFFFF",
                    width=gap_width,
                )

                if owner in (P1, P2):
                    dot_r = max(2.5, cell_size * 0.17)
                    cx = (x1 + x2) / 2
                    cy = (y1 + y2) / 2
                    dot_fill = "#111827" if owner == P1 else "#FFFFFF"
                    dot_outline = "#FFFFFF" if owner == P1 else "#111827"
                    self.canvas.create_oval(
                        cx - dot_r, cy - dot_r, cx + dot_r, cy + dot_r,
                        fill=dot_fill, outline=dot_outline, width=1.2
                    )

    def refresh_ui(self):
        self.draw_board()

        p1_count = len(get_region(self.state, P1))
        p2_count = len(get_region(self.state, P2))

        game_over, winner = check_game_over(self.state)
        if game_over:
            winner_text = f"Igrač P{winner}" if winner in (P1, P2) else "Nerešeno"
            self.status_label.config(
                text=f"Kraj igre — Pobednik: {winner_text}  |  P1 (●): {p1_count} | P2 (○): {p2_count}"
            )
            for idx, btn in self.color_buttons.items():
                btn.config(text=str(idx), relief=tk.FLAT, cursor="arrow")
            return

        legal = set(get_legal_moves(self.state, self.state.current_player))
        actor_label = "Čovek" if self.first_actor == "human" else "Računar"

        for idx, btn in self.color_buttons.items():
            if idx in legal:
                btn.config(text=str(idx), relief=tk.RAISED, bd=2, cursor="hand2")
            else:
                btn.config(text=f"{idx}\n✕", relief=tk.SUNKEN, bd=1, cursor="hand2")

        self.status_label.config(
            text=(
                f"Na potezu: P{self.state.current_player} ({actor_label})  |  "
                f"P1 (●): {p1_count}  P2 (○): {p2_count}  |  "
                f"Dozvoljene boje: {sorted(legal)}"
            )
        )

    def on_color_selected(self, color_idx):
        game_over, _ = check_game_over(self.state)
        if game_over:
            messagebox.showinfo("Kraj igre", "Igra je već završena.")
            return

        if is_valid_move(self.state, color_idx, self.state.current_player):
            msg = f"Boja {color_idx} je DOZVOLJEN potez za igrača P{self.state.current_player}."
            self.status_label.config(text=f"✓ {msg} (Primena poteza je u II fazi.)")
            messagebox.showinfo("Provera poteza", msg)
        else:
            msg = f"Boja {color_idx} NIJE dozvoljen potez za igrača P{self.state.current_player}."
            self.status_label.config(text=f"✕ {msg}")
            messagebox.showwarning("Neispravan potez", msg)


def launch_setup_window():
    setup = tk.Tk()
    setup.title("Podešavanje — Territory Duel (Faza I)")
    setup.geometry("380x430")
    setup.configure(bg="#F1F5F9")
    setup.resizable(False, False)

    icon_img = make_window_icon()
    setup.iconphoto(False, icon_img)

    card = tk.Frame(
        setup,
        bg="#FFFFFF",
        padx=18,
        pady=14,
        highlightbackground="#CBD5E1",
        highlightthickness=1,
    )
    card.pack(fill=tk.BOTH, expand=True, padx=14, pady=14)

    tk.Label(
        card,
        text="Podešavanje partije",
        font=(FONT_FAMILY, 13, "bold"),
        fg="#0F172A",
        bg="#FFFFFF",
    ).pack(pady=(0, 8))

    grid_inputs = tk.Frame(card, bg="#FFFFFF")
    grid_inputs.pack(fill=tk.X, pady=(0, 8))

    tk.Label(
        grid_inputs,
        text="Dimenzija N (2–30):",
        font=(FONT_FAMILY, 10),
        fg="#334155",
        bg="#FFFFFF",
    ).grid(row=0, column=0, sticky="w", pady=3)
    n_entry = tk.Entry(
        grid_inputs,
        width=8,
        justify="center",
        font=(FONT_FAMILY, 10, "bold"),
        relief=tk.SOLID,
        bd=1,
    )
    n_entry.insert(0, "10")
    n_entry.grid(row=0, column=1, padx=(10, 0), pady=3)

    tk.Label(
        grid_inputs,
        text="Broj boja K (2–15):",
        font=(FONT_FAMILY, 10),
        fg="#334155",
        bg="#FFFFFF",
    ).grid(row=1, column=0, sticky="w", pady=3)
    k_entry = tk.Entry(
        grid_inputs,
        width=8,
        justify="center",
        font=(FONT_FAMILY, 10, "bold"),
        relief=tk.SOLID,
        bd=1,
    )
    k_entry.insert(0, "8")
    k_entry.grid(row=1, column=1, padx=(10, 0), pady=3)

    tk.Label(
        card,
        text="Ko igra prvi?",
        font=(FONT_FAMILY, 10, "bold"),
        fg="#0F172A",
        bg="#FFFFFF",
    ).pack(anchor="w", pady=(4, 2))
    first_actor_var = tk.StringVar(value="human")
    tk.Radiobutton(
        card, text="Čovek", variable=first_actor_var, value="human",
        font=(FONT_FAMILY, 9), bg="#FFFFFF", activebackground="#FFFFFF"
    ).pack(anchor="w")
    tk.Radiobutton(
        card, text="Računar", variable=first_actor_var, value="ai",
        font=(FONT_FAMILY, 9), bg="#FFFFFF", activebackground="#FFFFFF"
    ).pack(anchor="w")

    tk.Label(
        card,
        text="Koji igrač igra prvi?",
        font=(FONT_FAMILY, 10, "bold"),
        fg="#0F172A",
        bg="#FFFFFF",
    ).pack(anchor="w", pady=(6, 2))
    first_player_var = tk.IntVar(value=P1)
    tk.Radiobutton(
        card, text="Igrač P1 (crni, gore-levo)", variable=first_player_var, value=P1,
        font=(FONT_FAMILY, 9), bg="#FFFFFF", activebackground="#FFFFFF"
    ).pack(anchor="w")
    tk.Radiobutton(
        card, text="Igrač P2 (beli, dole-desno)", variable=first_player_var, value=P2,
        font=(FONT_FAMILY, 9), bg="#FFFFFF", activebackground="#FFFFFF"
    ).pack(anchor="w")

    def start_game():
        try:
            n = int(n_entry.get().strip())
            k = int(k_entry.get().strip())
        except ValueError:
            messagebox.showerror("Greška", "N i K moraju biti celi brojevi.")
            return

        if not validate_params(n, k):
            messagebox.showerror("Greška", "Unesite N između 2 i 30, a K između 2 i 15.")
            return

        state = create_initial_state(n=n, k=k, first_player=first_player_var.get())
        first_actor = first_actor_var.get()
        setup.destroy()

        game_root = tk.Tk()
        TerritoryDuelGUI(game_root, state, first_actor)
        game_root.mainloop()

    tk.Button(
        card,
        text="Pokreni igru",
        font=(FONT_FAMILY, 10, "bold"),
        bg="#2563EB",
        fg="#FFFFFF",
        activebackground="#1D4ED8",
        activeforeground="#FFFFFF",
        relief=tk.FLAT,
        padx=18,
        pady=7,
        cursor="hand2",
        command=start_game,
    ).pack(side=tk.BOTTOM, pady=(10, 4))

    setup.mainloop()


if __name__ == "__main__":
    launch_setup_window()