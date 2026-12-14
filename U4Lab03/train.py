import contextlib, json, math, os, random, sys, time
import multiprocessing as mp

import Lab3_othello_shell as bots

TIME = 4.5
POPULATION = 10     # mutants per generation
PARENTS = 3         # top mutants averaged into the next generation
OPENINGS = 1        # openings per opponent (each played as both colors)
PAST_GENS = 3       # max old generations to play against
OPENING_PLIES = 6   # random moves at the start of each game
WIN_BONUS = 10      # winning is worth this many extra discs
BENCH_EVERY = 5     # benchmark every N generations
BENCH_SEEDS = range(5)
STATE_FILE = "v3_training.json"
WORKERS = int(os.environ.get("SLURM_CPUS_PER_TASK", max(1, (os.cpu_count() or 2) - 1)))

KEYS = ["eval_score_amount", "eval_score_evolve_amount", "eval_corner_amount",
        "eval_diff_moves_amount", "eval_edge_amount", "eval_corner_diag_amount",
        "eval_frontier_amount"]  # NEW

# (name, class, weights, importance)
FIXED = [("NeelBot", "NeelBot", None, 1.5),  # NEW
         ("ClaudeBot", "ClaudeBot", None, 1.5),
         ("GeminiBot", "GeminiBot", None, 1.0),
         ("V2", "V2", None, 1.0),
         ("V1", "V1", None, 1.0),
         ("Random", "RandomBot", None, 0.25)]

HEX = {"@": "#000000", "O": "#ffffff"}   # your bots expect these
OTHER = {"@": "O", "O": "@"}


# ---------- playing games ----------
def make_bot(kind, weights, limit):
    cls = getattr(bots, kind)
    if kind in ("V3", "ClaudeBot", "GeminiBot"):
        bot = cls(time_limit=limit)
    else:
        bot = cls()
    for key, value in (weights or {}).items():
        setattr(bot, key, value)
    return bot


def legal_moves(board, color):
    moves = {}
    for r in range(8):
        for c in range(8):
            if board[r][c] == ".":
                flipped = bots._ref_flips(board, r, c, color)
                if flipped:
                    moves[(r, c)] = flipped
    return moves


def play(job):
    """Play one game. Returns V3's disc margin."""
    weights, kind, opp_weights, seed, me, limit = job
    random.seed(seed)           # for RandomBot
    opening = random.Random(seed)
    board = [["."] * 8 for _ in range(8)]
    board[3][3] = board[4][4] = "O"
    board[3][4] = board[4][3] = "@"
    players = {me: make_bot("V3", weights, limit),
               OTHER[me]: make_bot(kind, opp_weights, limit)}
    turn, ply, passes = "@", 0, 0

    # hide the bots' debug prints
    with open(os.devnull, "w") as null, contextlib.redirect_stdout(null):
        while passes < 2:
            moves = legal_moves(board, turn)
            if not moves:
                passes += 1
                turn = OTHER[turn]
                continue
            passes = 0
            if ply < OPENING_PLIES:
                move = opening.choice(list(moves))
            else:
                copy = [row[:] for row in board]
                move = tuple(players[turn].best_strategy(copy, HEX[turn])[0])
            if move not in moves:
                raise RuntimeError(f"illegal move {move} in game vs {kind}")
            for r, c in moves[move] + [move]:
                board[r][c] = turn
            turn = OTHER[turn]
            ply += 1

    cells = sum(board, [])
    return cells.count(me) - cells.count(OTHER[me])


def evaluate(pool, candidates, opponents, seeds, limit=TIME):
    """Returns (score, {opponent: average margin}) for each candidate."""
    jobs = [(w, kind, ow, seed, color, limit)
            for w in candidates
            for _, kind, ow, _ in opponents
            for seed in seeds
            for color in ("@", "O")]
    margins = iter(pool.map(play, jobs, chunksize=1))

    results = []
    for _ in candidates:
        total, averages = 0.0, {}
        for name, _, _, importance in opponents:
            games = [next(margins) for _ in range(2 * len(seeds))]
            averages[name] = sum(games) / len(games)
            points = sum(d + WIN_BONUS * ((d > 0) - (d < 0)) for d in games)
            total += importance * points / len(games)
        results.append((total / sum(o[3] for o in opponents), averages))
    return results


# ---------- evolution ----------
def mutate(weights, sigma):
    return {k: min(100.0, max(0.05, v * math.exp(sigma * random.gauss(0, 1))))
            for k, v in weights.items()}


def past_opponents(gens):
    latest = len(gens) - 1
    picks = [latest] + random.sample(range(latest), min(PAST_GENS - 1, latest))
    return [(f"gen{i}", "V3", gens[i], 1.0) for i in picks]


def save(state):
    with open(STATE_FILE + ".tmp", "w") as f:
        json.dump(state, f, indent=2)
    os.replace(STATE_FILE + ".tmp", STATE_FILE)   # safe if interrupted


def fmt(averages):
    return "  ".join(f"{name} {avg:+.1f}" for name, avg in averages.items())


def benchmark(pool, state):
    """Fixed opponents and openings, so generations are comparable."""
    weights = state["gens"][-1]
    score, averages = evaluate(pool, [weights], FIXED, BENCH_SEEDS)[0]
    print(f"\n[BENCHMARK gen {len(state['gens']) - 1}] score {score:+.1f} | {fmt(averages)}")
    if state["best_score"] is None or score > state["best_score"]:
        state["best"], state["best_score"] = weights, score
        save(state)
        print("New best! Paste into V3.__init__:")
        for k, v in weights.items():
            print(f"        self.{k} = {v:.3f}")
    print()


def train(pool):
    # NEW: stop early if V3 can't use the frontier weight
    if not hasattr(bots.V3, "frontier_diff"):
        sys.exit("Add frontier_diff to V3 first.")

    if os.path.exists(STATE_FILE):
        with open(STATE_FILE) as f:
            state = json.load(f)
    else:
        start = make_bot("V3", None, TIME)
        state = {"gens": [{k: getattr(start, k) for k in KEYS}],
                 "sigma": 0.35, "best": None, "best_score": None}
        save(state)

    # NEW: upgrade saved weights that predate the frontier term
    key = "eval_frontier_amount"
    if key not in state["gens"][-1]:
        for old in state["gens"][:-1] + [state["best"]]:
            if old is not None:
                old[key] = 0
        state["gens"][-1][key] = 5
        save(state)

    # NEW: re-score the old best if the opponents changed
    names = [o[0] for o in FIXED]
    if state.get("opponents") != names:
        if state["best"] is not None:
            print("Re-scoring your best weights...")
            state["best_score"] = evaluate(pool, [state["best"]], FIXED, BENCH_SEEDS)[0][0]
        state["opponents"] = names
        save(state)

    if state["best"] is None:
        print("Measuring your starting weights...")
        benchmark(pool, state)

    while True:
        began = time.time()
        parent = state["gens"][-1]
        candidates = [parent] + [mutate(parent, state["sigma"]) for _ in range(POPULATION)]
        opponents = FIXED + past_opponents(state["gens"])
        seeds = [random.randrange(1000, 10**9) for _ in range(OPENINGS)]

        results = evaluate(pool, candidates, opponents, seeds)
        ranked = sorted(zip(results, candidates), key=lambda x: x[0][0], reverse=True)
        child = {k: math.exp(sum(math.log(w[k]) for _, w in ranked[:PARENTS]) / PARENTS)
                 for k in KEYS}

        state["gens"].append(child)
        state["sigma"] = max(0.1, state["sigma"] * 0.97)
        save(state)

        gen = len(state["gens"]) - 1
        score, averages = ranked[0][0]
        print(f"gen {gen} ({time.time() - began:.0f}s) top score {score:+.1f} | {fmt(averages)}")
        if gen % BENCH_EVERY == 0:
            benchmark(pool, state)


def check(pool):
    """Original vs best weights on new openings at 0.5 s per move."""
    with open(STATE_FILE) as f:
        state = json.load(f)
    for label, weights in (("original", state["gens"][0]), ("best", state["best"])):
        score, averages = evaluate(pool, [weights], FIXED, range(500, 510), limit=0.5)[0]
        print(f"{label:9} score {score:+.1f} | {fmt(averages)}")


if __name__ == "__main__":
    with mp.Pool(WORKERS) as pool:
        if sys.argv[1:] == ["check"]:
            check(pool)
        else:
            train(pool)