import contextlib
import copy
import importlib
import inspect
import io
import queue
import sys
import threading
import time
import traceback
import tkinter as tk

BOT_MODULE = "Lab3_othello_shell"
SIZE = 8
TILE = 56
MARGIN = 24
BLACK = "#000000"
WHITE = "#ffffff"
SYM = {BLACK: "@", WHITE: "O"}
OPP = {BLACK: WHITE, WHITE: BLACK}
NAME = {BLACK: "Black", WHITE: "White"}
DIRS = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
HUMAN = "Human"
GREEN = "#2e7d32"
LINE = "#1b4d1f"
HINT = "#9ccc65"
LAST = "#e53935"


def new_board():
    b = [["."] * SIZE for _ in range(SIZE)]
    m = SIZE // 2
    b[m - 1][m - 1] = b[m][m] = "O"
    b[m - 1][m] = b[m][m - 1] = "@"
    return b


def flips(board, x, y, color):
    if board[x][y] != ".":
        return []
    me, them = SYM[color], SYM[OPP[color]]
    out = []
    for dx, dy in DIRS:
        run = []
        i, j = x + dx, y + dy
        while 0 <= i < SIZE and 0 <= j < SIZE and board[i][j] == them:
            run.append((i, j))
            i += dx
            j += dy
        if run and 0 <= i < SIZE and 0 <= j < SIZE and board[i][j] == me:
            out += run
    return out


def legal_moves(board, color):
    out = {}
    for x in range(SIZE):
        for y in range(SIZE):
            f = flips(board, x, y, color)
            if f:
                out[(x, y)] = f
    return out


def apply_move(board, color, move, flipped):
    x, y = move
    board[x][y] = SYM[color]
    for i, j in flipped:
        board[i][j] = SYM[color]


def counts(board):
    flat = [c for col in board for c in col]
    return flat.count("@"), flat.count("O")


def square(move):
    return chr(ord("a") + move[0]) + str(move[1] + 1)


def print_board(board):
    print("  " + " ".join(chr(ord("a") + i) for i in range(SIZE)))
    for y in range(SIZE):
        print(str(y + 1) + " " + " ".join(board[x][y] for x in range(SIZE)))
    print()


def load_bots(reload=False):
    if reload and BOT_MODULE in sys.modules:
        mod = importlib.reload(sys.modules[BOT_MODULE])
    else:
        mod = importlib.import_module(BOT_MODULE)
    bots = {}
    for name, obj in vars(mod).items():
        if inspect.isclass(obj) and obj.__module__ == mod.__name__ and callable(getattr(obj, "best_strategy", None)):
            bots[name] = obj
    return bots


def ask_bot(bot, board, color, quiet):
    ctx = contextlib.redirect_stdout(io.StringIO()) if quiet else contextlib.nullcontext()
    start = time.perf_counter()
    try:
        with ctx:
            result = bot.best_strategy(board, color)
        move = (int(result[0][0]), int(result[0][1]))
        err = None
    except Exception:
        move, err = None, traceback.format_exc()
    return move, err, time.perf_counter() - start


def play_headless(black_cls, white_cls, quiet, alive):
    bots = {BLACK: black_cls(), WHITE: white_cls()}
    board = new_board()
    turn = BLACK
    maxt = {BLACK: 0.0, WHITE: 0.0}
    while alive():
        moves = legal_moves(board, turn)
        if not moves:
            if not legal_moves(board, OPP[turn]):
                b, w = counts(board)
                return b, w, maxt, None
            turn = OPP[turn]
            continue
        move, err, dt = ask_bot(bots[turn], copy.deepcopy(board), turn, quiet)
        maxt[turn] = max(maxt[turn], dt)
        if err or move not in moves:
            why = err.strip().splitlines()[-1] if err else "illegal move " + str(move)
            return None, None, maxt, (turn, why)
        apply_move(board, turn, move, moves[move])
        turn = OPP[turn]
    return None


class App:
    def __init__(self, root):
        self.root = root
        root.title("Othello")
        root.resizable(False, False)
        self.q = queue.Queue()
        self.gen = 0
        self.frame = None
        self.bots = {}
        self.load_error = None
        self.sel = {BLACK: tk.StringVar(value=HUMAN), WHITE: tk.StringVar(value=HUMAN)}
        self.delay = tk.DoubleVar(value=0.2)
        self.quiet = tk.BooleanVar(value=False)
        self.print_boards = tk.BooleanVar(value=False)
        self.batch_n = tk.StringVar(value="10")
        self.batch_swap = tk.BooleanVar(value=True)
        self.reload_bots(first=True)
        self.poll()
        self.show_menu()

    def poll(self):
        try:
            while True:
                self.q.get_nowait()()
        except queue.Empty:
            pass
        self.root.after(30, self.poll)

    def new_screen(self):
        self.gen += 1
        if self.frame:
            self.frame.destroy()
        self.frame = tk.Frame(self.root, padx=16, pady=16)
        self.frame.pack()
        return self.frame

    def delay_ms(self):
        return int(self.delay.get() * 1000)

    def reload_bots(self, first=False):
        try:
            self.bots = load_bots(reload=not first)
            self.load_error = None
        except Exception:
            self.bots = {}
            self.load_error = traceback.format_exc().strip().splitlines()[-1]
        for c in (BLACK, WHITE):
            if self.sel[c].get() not in self.bots:
                self.sel[c].set(HUMAN)
        if not first:
            self.show_menu("Reloaded " + BOT_MODULE if not self.load_error else "")

    def show_menu(self, note=""):
        f = self.new_screen()
        tk.Label(f, text="Othello", font=("TkDefaultFont", 18, "bold")).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))
        options = [HUMAN] + list(self.bots)
        for col, c in enumerate((BLACK, WHITE)):
            box = tk.LabelFrame(f, text=NAME[c], padx=10, pady=6)
            box.grid(row=1, column=col, sticky="nsew", padx=(0, 8) if col == 0 else 0)
            for name in options:
                tk.Radiobutton(box, text=name, variable=self.sel[c], value=name, anchor="w").pack(fill="x")
        if self.load_error:
            tk.Label(f, text="Couldn't load " + BOT_MODULE + ": " + self.load_error, fg="#b00020", wraplength=380, justify="left").grid(row=2, column=0, columnspan=2, sticky="w", pady=(8, 0))
        opts = tk.Frame(f)
        opts.grid(row=3, column=0, columnspan=2, sticky="w", pady=(12, 0))
        tk.Label(opts, text="Delay between moves (s)").grid(row=0, column=0, sticky="w")
        tk.Scale(opts, variable=self.delay, from_=0, to=2, resolution=0.1, orient="horizontal", length=160).grid(row=0, column=1, sticky="w")
        tk.Checkbutton(opts, text="Hide bot prints", variable=self.quiet).grid(row=1, column=0, columnspan=2, sticky="w")
        tk.Checkbutton(opts, text="Print boards to console", variable=self.print_boards).grid(row=2, column=0, columnspan=2, sticky="w")
        btns = tk.Frame(f)
        btns.grid(row=4, column=0, columnspan=2, sticky="we", pady=(12, 0))
        tk.Button(btns, text="Play", width=10, command=self.start_game).pack(side="left")
        tk.Button(btns, text="Swap sides", command=self.swap_sides).pack(side="left", padx=6)
        tk.Button(btns, text="Reload bots", command=self.reload_bots).pack(side="left")
        batch = tk.LabelFrame(f, text="Batch (bots only, no board)", padx=10, pady=6)
        batch.grid(row=5, column=0, columnspan=2, sticky="we", pady=(12, 0))
        tk.Label(batch, text="Games").pack(side="left")
        tk.Spinbox(batch, from_=1, to=1000, textvariable=self.batch_n, width=5).pack(side="left", padx=(4, 10))
        tk.Checkbutton(batch, text="Alternate colors", variable=self.batch_swap).pack(side="left")
        tk.Button(batch, text="Run", command=self.start_batch).pack(side="right")
        self.menu_note = tk.Label(f, text=note, fg="#555555", anchor="w")
        self.menu_note.grid(row=6, column=0, columnspan=2, sticky="w", pady=(8, 0))

    def swap_sides(self):
        b, w = self.sel[BLACK].get(), self.sel[WHITE].get()
        self.sel[BLACK].set(w)
        self.sel[WHITE].set(b)

    def label(self, c):
        return NAME[c] + " (" + self.players[c] + ")"

    def start_game(self):
        self.players = {c: self.sel[c].get() for c in (BLACK, WHITE)}
        self.show_game()

    def swap_rematch(self):
        self.players = {BLACK: self.players[WHITE], WHITE: self.players[BLACK]}
        self.sel[BLACK].set(self.players[BLACK])
        self.sel[WHITE].set(self.players[WHITE])
        self.show_game()

    def show_game(self):
        self.bot_objs = {}
        for c in (BLACK, WHITE):
            if self.players[c] != HUMAN:
                try:
                    self.bot_objs[c] = self.bots[self.players[c]]()
                except Exception:
                    self.show_menu("Couldn't create " + self.players[c] + ": " + traceback.format_exc().strip().splitlines()[-1])
                    return
        f = self.new_screen()
        self.board = new_board()
        self.turn = BLACK
        self.last = None
        self.moves = {}
        self.over = False
        self.move_no = 0
        self.info = ""
        self.times = {BLACK: [], WHITE: []}
        side = MARGIN * 2 + TILE * SIZE
        self.canvas = tk.Canvas(f, width=side, height=side, highlightthickness=0, bg=f.cget("bg"))
        self.canvas.grid(row=0, column=0)
        self.canvas.bind("<Button-1>", self.click)
        panel = tk.Frame(f, padx=14)
        panel.grid(row=0, column=1, sticky="n")
        self.score_lbl = {}
        for c in (BLACK, WHITE):
            row = tk.Frame(panel)
            row.pack(fill="x", pady=2)
            dot = tk.Canvas(row, width=18, height=18, highlightthickness=0, bg=f.cget("bg"))
            dot.create_oval(2, 2, 16, 16, fill=c, outline="#000000")
            dot.pack(side="left")
            lbl = tk.Label(row, text="", anchor="w", font=("TkDefaultFont", 12))
            lbl.pack(side="left", padx=6)
            self.score_lbl[c] = lbl
        self.status = tk.Label(panel, text="", anchor="w", justify="left", wraplength=230)
        self.status.pack(fill="x", pady=(10, 0))
        self.stats = tk.Label(panel, text="", anchor="w", justify="left", font=("TkFixedFont", 9))
        self.stats.pack(fill="x", pady=(10, 0))
        btns = tk.Frame(panel)
        btns.pack(fill="x", pady=(14, 0))
        tk.Button(btns, text="Rematch", command=self.show_game).pack(fill="x")
        tk.Button(btns, text="Swap colors and rematch", command=self.swap_rematch).pack(fill="x", pady=4)
        tk.Button(btns, text="Main menu", command=self.show_menu).pack(fill="x")
        self.draw()
        gen = self.gen
        self.root.after(50, lambda: self.advance(gen))

    def say(self, text):
        self.status.config(text="\n".join(t for t in (self.info, text) if t))

    def stats_text(self):
        lines = ["Move " + str(self.move_no), "        last    max   total"]
        for c in (BLACK, WHITE):
            t = self.times[c]
            if t:
                lines.append("%-6s %6.2f %6.2f %7.2f" % (NAME[c], t[-1], max(t), sum(t)))
            else:
                lines.append("%-6s      -      -       -" % NAME[c])
        return "\n".join(lines)

    def draw(self):
        cv = self.canvas
        cv.delete("all")
        for i in range(SIZE):
            cv.create_text(MARGIN + i * TILE + TILE / 2, MARGIN / 2, text=chr(ord("a") + i))
            cv.create_text(MARGIN / 2, MARGIN + i * TILE + TILE / 2, text=str(i + 1))
        human = not self.over and self.players[self.turn] == HUMAN
        for x in range(SIZE):
            for y in range(SIZE):
                x0, y0 = MARGIN + x * TILE, MARGIN + y * TILE
                cx, cy = x0 + TILE / 2, y0 + TILE / 2
                cv.create_rectangle(x0, y0, x0 + TILE, y0 + TILE, fill=GREEN, outline=LINE)
                cell = self.board[x][y]
                if cell != ".":
                    cv.create_oval(x0 + 5, y0 + 5, x0 + TILE - 5, y0 + TILE - 5, fill=BLACK if cell == "@" else WHITE, outline="#000000")
                elif human and (x, y) in self.moves:
                    cv.create_oval(cx - 7, cy - 7, cx + 7, cy + 7, fill=HINT, outline="")
        if self.last:
            cx = MARGIN + self.last[0] * TILE + TILE / 2
            cy = MARGIN + self.last[1] * TILE + TILE / 2
            cv.create_oval(cx - 4, cy - 4, cx + 4, cy + 4, fill=LAST, outline="")
        b, w = counts(self.board)
        for c, n in ((BLACK, b), (WHITE, w)):
            mark = "  ◀" if not self.over and self.turn == c else ""
            self.score_lbl[c].config(text=self.players[c] + ": " + str(n) + mark)
        self.stats.config(text=self.stats_text())

    def advance(self, gen):
        if gen != self.gen or self.over:
            return
        moves = legal_moves(self.board, self.turn)
        if not moves:
            if not legal_moves(self.board, OPP[self.turn]):
                self.finish()
                return
            self.info = self.label(self.turn) + " has no moves and passes"
            self.turn = OPP[self.turn]
            self.moves = {}
            self.draw()
            self.say("")
            self.root.after(max(400, self.delay_ms()), lambda: self.advance(gen))
            return
        self.moves = moves
        self.draw()
        if self.players[self.turn] == HUMAN:
            self.say(self.label(self.turn) + " to move")
            return
        self.say(self.label(self.turn) + " is thinking...")
        bot, color, quiet = self.bot_objs[self.turn], self.turn, self.quiet.get()
        snapshot = copy.deepcopy(self.board)

        def work():
            res = ask_bot(bot, snapshot, color, quiet)
            self.q.put(lambda: self.bot_done(gen, res))

        threading.Thread(target=work, daemon=True).start()

    def bot_done(self, gen, res):
        if gen != self.gen:
            return
        move, err, dt = res
        self.times[self.turn].append(dt)
        if err:
            print(err, file=sys.stderr)
            self.finish((self.turn, err.strip().splitlines()[-1]))
            return
        if move not in self.moves:
            self.finish((self.turn, "illegal move " + str(move)))
            return
        self.play(move)

    def click(self, e):
        if self.over or self.players[self.turn] != HUMAN:
            return
        move = ((e.x - MARGIN) // TILE, (e.y - MARGIN) // TILE)
        if e.x >= MARGIN and e.y >= MARGIN and move in self.moves:
            self.play(move)

    def play(self, move):
        gen = self.gen
        mover = self.turn
        apply_move(self.board, mover, move, self.moves[move])
        self.last = move
        self.move_no += 1
        self.info = self.label(mover) + " played " + square(move)
        self.turn = OPP[mover]
        self.moves = {}
        self.draw()
        self.say("")
        if self.print_boards.get():
            print(self.info)
            print_board(self.board)
        wait = self.delay_ms() if HUMAN not in self.players.values() or self.players[self.turn] != HUMAN else 0
        self.root.after(max(1, wait), lambda: self.advance(gen))

    def finish(self, forfeit=None):
        self.over = True
        self.moves = {}
        b, w = counts(self.board)
        if forfeit:
            c, why = forfeit
            text = self.label(c) + " forfeits: " + why + "\n" + self.label(OPP[c]) + " wins"
        elif b > w:
            text = self.label(BLACK) + " wins " + str(b) + "-" + str(w)
        elif w > b:
            text = self.label(WHITE) + " wins " + str(w) + "-" + str(b)
        else:
            text = "Draw " + str(b) + "-" + str(w)
        self.draw()
        self.say(text)
        if self.print_boards.get():
            print_board(self.board)
            print(text)
            print(self.stats_text())
            print()

    def start_batch(self):
        a, b = self.sel[BLACK].get(), self.sel[WHITE].get()
        if HUMAN in (a, b):
            self.menu_note.config(text="Batch needs two bots", fg="#b00020")
            return
        try:
            n = max(1, int(self.batch_n.get()))
        except ValueError:
            self.menu_note.config(text="Games has to be a number", fg="#b00020")
            return
        swap = self.batch_swap.get()
        cls_a, cls_b = self.bots[a], self.bots[b]
        f = self.new_screen()
        gen = self.gen
        self.batch = {
            "a": a, "b": b, "n": n, "done": 0, "draws": 0,
            "wins": {"A": 0, "B": 0}, "as_black": {"A": 0, "B": 0},
            "forfeits": {"A": 0, "B": 0}, "maxt": {"A": 0.0, "B": 0.0},
            "margin": 0, "last_error": "",
        }
        tk.Label(f, text=a + " (A) vs " + b + " (B)", font=("TkDefaultFont", 14, "bold")).pack(anchor="w")
        self.batch_lbl = tk.Label(f, text="", justify="left", anchor="w", font=("TkFixedFont", 10))
        self.batch_lbl.pack(anchor="w", pady=(10, 0))
        btns = tk.Frame(f)
        btns.pack(fill="x", pady=(14, 0))
        tk.Button(btns, text="Run again", command=self.start_batch).pack(side="left")
        tk.Button(btns, text="Main menu", command=self.show_menu).pack(side="left", padx=6)
        self.render_batch()

        def work():
            for i in range(n):
                if self.gen != gen:
                    return
                a_black = not (swap and i % 2)
                cb, cw = (cls_a, cls_b) if a_black else (cls_b, cls_a)
                res = play_headless(cb, cw, True, lambda: self.gen == gen)
                if res is None:
                    return
                self.q.put(lambda res=res, a_black=a_black: self.batch_record(gen, a_black, res))

        threading.Thread(target=work, daemon=True).start()

    def batch_record(self, gen, a_black, res):
        if gen != self.gen:
            return
        bc, wc, maxt, forfeit = res
        st = self.batch
        side_a = BLACK if a_black else WHITE
        st["done"] += 1
        st["maxt"]["A"] = max(st["maxt"]["A"], maxt[side_a])
        st["maxt"]["B"] = max(st["maxt"]["B"], maxt[OPP[side_a]])
        if forfeit:
            loser = "A" if forfeit[0] == side_a else "B"
            winner = "B" if loser == "A" else "A"
            st["forfeits"][loser] += 1
            st["last_error"] = st[loser.lower()] + ": " + forfeit[1]
        else:
            sa, sb = (bc, wc) if a_black else (wc, bc)
            st["margin"] += sa - sb
            winner = "A" if sa > sb else "B" if sb > sa else None
        if winner is None:
            st["draws"] += 1
        else:
            st["wins"][winner] += 1
            winner_side = side_a if winner == "A" else OPP[side_a]
            if winner_side == BLACK:
                st["as_black"][winner] += 1
        self.render_batch()

    def render_batch(self):
        st = self.batch
        status = "Done" if st["done"] == st["n"] else "Running"
        lines = [
            status + ": " + str(st["done"]) + "/" + str(st["n"]) + " games",
            "",
            "%-14s %5s %8s %7s %9s" % ("", "wins", "as black", "forfeit", "max time"),
        ]
        for k in ("A", "B"):
            name = (st[k.lower()] + " (" + k + ")")[:14]
            lines.append("%-14s %5d %8d %7d %8.2fs" % (name, st["wins"][k], st["as_black"][k], st["forfeits"][k], st["maxt"][k]))
        lines.append("%-14s %5d" % ("Draws", st["draws"]))
        if st["done"]:
            lines.append("")
            lines.append("Avg disc margin for A: %+.1f" % (st["margin"] / st["done"]))
        if st["last_error"]:
            lines.append("")
            lines.append("Last forfeit: " + st["last_error"])
        self.batch_lbl.config(text="\n".join(lines))


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()