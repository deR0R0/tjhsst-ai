import cProfile
import pstats
import random
from Lab3_othello_shell import RandomBot, Best_AI_bot

random.seed(0)  # same game every run, so timings are comparable

# same starting position as the runner
board = [["."] * 8 for _ in range(8)]
board[3][3] = board[4][4] = "O"
board[3][4] = board[4][3] = "@"

best = Best_AI_bot()
rand = RandomBot()
best.x_max = best.y_max = 8  # needed before calling find_moves

profiler = cProfile.Profile()
color, other = "@", "O"  # black goes first

while True:
    if not best.find_moves(board, color):      # pass
        color, other = other, color
        if not best.find_moves(board, color):  # game over
            break

    code = "#000000" if color == "@" else "#ffffff"
    if color == "@":
        profiler.enable()    # only measure your bot
        move, _ = best.best_strategy(board, code)
        profiler.disable()
    else:
        move, _ = rand.best_strategy(board, code)

    flipped = best.find_flipped(board, *move, color)
    board, _ = best.make_move(board, color, move, flipped, 0)  # hash not needed here
    color, other = other, color

pstats.Stats(profiler).sort_stats("tottime").print_stats(10)