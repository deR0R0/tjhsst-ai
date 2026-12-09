# Name:
# Date:

"""
plans:
- implement and actual eval function
"""

import random, time

class RandomBot:
    def __init__(self):
        self.white = "O"
        self.black = "@"
        self.directions = [[-1, -1], [-1, 0], [-1, 1], [0, -1], [0, 1], [1, -1], [1, 0], [1, 1]]
        self.opposite_color = {self.black: self.white, self.white: self.black}
        self.x_max = None
        self.y_max = None

    def best_strategy(self, board, color):
        # returns best move
        self.x_max = len(board)
        self.y_max = len(board[0])
        if color == "#000000":
            color = "@"
        else:
            color = "O"

        ''' Your code goes here '''
        # get ze moves
        moves = self.find_moves(board, color)
        moves_list = list(moves)
        move_to_make = random.randint(0, len(moves_list)-1)
        return moves_list[move_to_make], 0

    def stones_left(self, board):
        # returns number of stones that can still be placed (empty spots)
        stones = 0
        for x in range(self.x_max):
            for y in range(self.y_max):
                if board[x][y] == ".":
                    stones += 1
        return stones

    def find_moves(self, board, color):
        # finds all possible moves
        moves = set()
        for x in range(len(board)):
            for y in range(len(board[0])):
                if board[x][y] != ".":
                    continue
                flipped = self.find_flipped(board, x, y, color)
                if flipped:
                    moves.add((x, y))
        return moves

    def find_flipped(self, board, x, y, color):
        # finds which chips would be flipped given a move and color
        flipped = set()
        opposite = self.opposite_color[color]

        # check all directions
        for move_x, move_y in self.directions:
            temp = set()
            moved_x, moved_y = x + move_x, y + move_y
            while 0 <= moved_x < self.x_max and 0 <= moved_y < self.y_max:
                square = board[moved_x][moved_y]
                if square == opposite: # opponent color, add to the temp list
                    temp.add((moved_x, moved_y))
                elif square == color: # our color, flush temp into flipped
                    flipped = flipped | temp
                    break
                else: # empty square; i dont think theres a way for a move to be valid?
                    break
                # make our move again
                moved_x, moved_y = moved_x + move_x, moved_y + move_y

        return flipped

class V3:
    def __init__(self, max_depth=3, time_limit=4.9):
        self.white = "O"
        self.black = "@"
        self.directions = [[-1, -1], [-1, 0], [-1, 1], [0, -1], [0, 1], [1, -1], [1, 0], [1, 1]]
        self.opposite_color = {self.black: self.white, self.white: self.black}
        self.x_max = None
        self.y_max = None
        rng = random.Random(127123) # rando seed
        self.zombrist_lookup = {
            self.black: [[rng.getrandbits(64) for _ in range(8)] for _ in range(8)],
            self.white: [[rng.getrandbits(64) for _ in range(8)] for _ in range(8)]
        }
        self.player_to_move = rng.getrandbits(64)
        self.lookup = {}
        self.cache_hit = 0
        self.cache_miss = 0

        self.eval_score_amount = 0.5
        self.eval_score_evolve_amount = 10
        self.eval_corner_amount = 1
        self.eval_diff_moves_amount = 1.5
        self.eval_edge_amount = 1
        self.eval_corner_diag_amount = 1

        self.game_turn = 0

        self.time_limit = time_limit
        self.max_depth = max_depth

    def best_strategy(self, board, color):
        # returns best move
        self.x_max = len(board)
        self.y_max = len(board[0])
        if color == "#000000":
            color = "@"
        else:
            color = "O"

        self.me = color

        ''' Your code goes here '''
        self.game_turn += 1
        # first, hash the board and add it to the lookup
        hashed_board = self.hash_board(board, color)
        moves = self.find_moves(board, color)
        curr_max_move = next(iter(moves))
        curr_max_value = float('-inf')
        # call negamax
        time_start = time.perf_counter()

        for depth in range(1, self.max_depth+1):
            if depth > 1 and (time.perf_counter() - time_start) >= self.time_limit:
                break

            alpha, beta = float('-inf'), float('inf')
            depth_best_move = None
            depth_best_value = float("-inf")
            try:
                for move, flipped in moves.items():
                    new_board, new_hash = self.make_move(board, color, move, flipped, hashed_board)
                    val = -self.negamax(new_board, self.opposite_color[color], depth, new_hash, -beta, -alpha, time_start)
                    if val > depth_best_value:
                        depth_best_value = val
                        depth_best_move = move
                    if val > alpha:
                        alpha = val
                if depth_best_move is not None:
                    curr_max_move = depth_best_move
                    curr_max_value = depth_best_value
            except TimeoutError:
                break

        return curr_max_move, 0

    def hash_board(self, board, color):
        h = 0
        
        for x in range(self.x_max):
            for y in range(self.y_max):
                if (square:=board[x][y]) in self.zombrist_lookup:
                    h ^= self.zombrist_lookup[square][x][y]

        if color == self.white: # the 2nd player
            h ^= self.player_to_move

        return h

    def negamax(self, board, color, search_depth, board_hash, alpha, beta, time_start):
        # returns best "value"

        if (time.perf_counter() - time_start) >= self.time_limit:
            raise TimeoutError

        # return hashed already
        if board_hash in self.lookup:
            cached_depth, cached_val, flag = self.lookup[board_hash]
            if cached_depth >= search_depth:
                match flag:
                    case "EXACT":
                        self.cache_hit += 1
                        return cached_val
                    case "LOWER":
                        alpha = max(alpha, cached_val)
                    case "HIGHER":
                        beta = min(beta, cached_val)
                if alpha >= beta:
                    self.cache_hit += 1
                    return cached_val

        old_alpha = alpha
        # no more moves for me
        if self.stones_left(board) == 0:
            print("cache hits: ", self.cache_hit)
            print("cache miss: ", self.cache_miss)
            print("cache hit %: ", (cachehit:=self.cache_hit/(self.cache_hit+self.cache_miss)*100))
            print("cache hit % ", "normal" if 10 <= cachehit <= 20 else "abnormal")
            return self.terminal_score(board, color)

        moves = self.find_moves(board, color)

        if len(moves) == 0:
            opp_moves = self.find_moves(board, self.opposite_color[color])
            if len(opp_moves) == 0:
                return self.terminal_score(board, color)
            # if current player has no moves, call minimax for opponent
            new_hash = board_hash ^ self.player_to_move
            return -self.negamax(board, self.opposite_color[color], search_depth-1, new_hash, -beta, -alpha, time_start)

        if search_depth <= 0:
            val = self.evaluate(board, color, moves)
            self.lookup[board_hash] = (0, val, "EXACT")
            return val

        # actual algo - maximizing all the time
        value = float("-inf")
        for move, flipped in self.sort_moves(board, moves):
            # make the move
            resulting_board, new_hash = self.make_move(board, color, move, flipped, board_hash)
            new_eval = -self.negamax(resulting_board, self.opposite_color[color], search_depth-1, new_hash, -beta, -alpha, time_start)
            value = max(value, new_eval)
            if value >= alpha:
                alpha = value
            if alpha >= beta:
                break
        if value <= old_alpha:
            flag = "HIGHER"
        elif value >= beta:
            flag = "LOWER"
        else:
            flag = "EXACT"
        self.lookup[board_hash] = (search_depth, value, flag)
        self.cache_miss += 1
        return value

    def sort_moves(self, board, moves):
        corners = {
            (0,0),
            (0, self.y_max-1),
            (self.x_max-1, 0),
            (self.x_max-1, self.y_max-1)
        }
        diag_corners = {
            (1,1),
            (1,self.y_max-2),
            (self.x_max-2,1),
            (self.x_max-2,self.y_max-2)
        }
        remaining = self.stones_left(board)

        # function needed to see which item is actually important. (corners and edges. middle doens't have extra heuristic while the diagonal to corner is worse)
        def move(item):
            move, flipped = item
            x, y = move
            prio = 0

            if move in corners:
                prio += 10000
            elif move in diag_corners: # don't prio the diagonal corners
                prio -= 500
            elif x in (0,self.x_max-1) or y in (0, self.y_max-1):
                prio += 100

            if remaining > 10:
                prio -= len(flipped) * 5
            else:
                prio += len(flipped) * 5
            return prio

        return sorted(moves.items(), key=move, reverse=True)


    def stones_left(self, board):
        # returns number of stones that can still be placed (empty spots)
        stones = 0
        for x in range(self.x_max):
            for y in range(self.y_max):
                if board[x][y] == ".":
                    stones += 1
        return stones

    def make_move(self, board: list, color, move, flipped: list, board_hash):
        # returns board that has been updated
        # board looks like [[BLACK< WHITE< BLACK]]
        opposite = self.opposite_color[color]
        board_copy = [col[:] for col in board]
        for flip in flipped:
            board_copy[flip[0]][flip[1]] = color
            board_hash ^= self.zombrist_lookup[opposite][flip[0]][flip[1]] ^ self.zombrist_lookup[color][flip[0]][flip[1]]
        board_copy[move[0]][move[1]] = color
        board_hash ^= self.zombrist_lookup[color][move[0]][move[1]]
        board_hash ^= self.player_to_move
        return board_copy, board_hash

    def eval_edges_count(self, board, color, corners):
        safe_edge_squares = set()

        for corner_x, corner_y in corners:
            if board[corner_x][corner_y] != color:
                continue
            safe_edge_squares.add((corner_x,corner_y))
            for direc_x, direc_y in ((0, 1 if corner_y == 0 else -1), (1 if corner_x == 0 else -1, 0)):
                nx, ny = corner_x + direc_x, corner_y + direc_y
                while 0 <= nx < self.x_max and 0 <= ny < self.y_max:
                    if board[nx][ny] != color:
                        break
                    safe_edge_squares.add((nx, ny))
                    nx += direc_x
                    ny += direc_y

        return len(safe_edge_squares-corners)

    def evaluate(self, board, color, possible_moves):
        # returns the utility value

        """
        planning:
        what are the things we want to take into account for this?
        - score of the game (my moves vs opp moves) ~ low impact (can sacrifice small amounts of pieces for a larger reward in the end)
        - corners should be worth many points, but need to evaulate IF WE TAKE IT, how many pieces do we give up to the opponent.
            - each corner worth maybe 5 points?
        - how many moves can the opponent make vs my moves. (should be worth half points while evaling)
        - edges should be worth ~ 2 points more than just a normal flip?
        """

        score = 0

        my_moves = possible_moves
        opp_moves = self.find_moves(board, self.opposite_color[color])

        # determine the "phase" of the game we're in depending on how many stones are left
        stones_left = self.stones_left(board)
        phase = "EARLY"
        if 28 <= stones_left < 48:
            phase = "MID"
        elif 0 <= stones_left <= 27:
            phase = "LATE"

        # look at diff between points
        score += self.eval_score_amount * self.score(board, color) * (self.eval_score_evolve_amount // self.stones_left(board))

        #
        corners = {
            (0,0),
            (0, self.y_max-1),
            (self.x_max-1, 0),
            (self.x_max-1, self.y_max-1)
        }

        # look at edges
        my_edges = self.eval_edges_count(board, color, corners)
        opp_edges = self.eval_edges_count(board, self.opposite_color[color], corners)
        score += self.eval_edge_amount * 4 * (my_edges-opp_edges)

        # we check corners because corners are a very big part of othello; can't flip over once you claim it!
        for corner_x, corner_y in corners:
            dx = 1 if corner_x == 0 else -1
            dy = 1 if corner_y == 0 else -1
            # check corners
            if board[corner_x][corner_y] == color:
                score += 10 * self.eval_corner_amount
            elif board[corner_x][corner_y] == self.opposite_color[color]:
                score -= 10 * self.eval_corner_amount

            # check corner diagonals
            diag_x, diag_y = corner_x + dx, corner_y + dy
            if board[diag_x][diag_y] == color and board[corner_x][corner_y] != color:
                score -= 10 * self.eval_corner_diag_amount
            elif board[diag_x][diag_y] == self.opposite_color[color] and board[corner_x][corner_y] != self.opposite_color[color]:
                score += 10 * self.eval_corner_diag_amount

            # check sides adj to corner!
            for side_x, side_y in ((corner_x + dx, corner_y), (corner_x, corner_y + dy)):
                if board[side_x][side_y] == color and board[corner_x][corner_y] != color:
                    score -= 5 * self.eval_edge_amount
                elif board[side_x][side_y] == self.opposite_color[color] and board[corner_x][corner_y] != self.opposite_color[color]:
                    score += 5 * self.eval_edge_amount

        # check opponent moves
        score += self.eval_diff_moves_amount * (len(my_moves)-len(opp_moves))
        

        return score

    def terminal_score(self, board, color):
        moves = self.score(board, color)
        if moves > 0:
            return 1000000 + moves
        elif moves < 0:
            return moves - 1000000
        else:
            return 0

    def score(self, board, color):
        # returns the score of the board
        me_moves = 0
        for x in range(len(board)):
            for y in range(len(board[0])):
                if board[x][y] == ".":
                    continue
                elif board[x][y] == color:
                    me_moves += 1
                else:
                    me_moves -= 1
        return me_moves

    def find_moves(self, board, color) -> dict:
        # finds all possible moves
        moves = {}
        for x in range(len(board)):
            for y in range(len(board[0])):
                if board[x][y] != ".":
                    continue
                flipped = self.find_flipped(board, x, y, color)
                if flipped:
                    moves[(x,y)] = flipped
        return moves

    def find_flipped(self, board, x, y, color):
        if board[x][y] != ".":
            return []
        flipped_stones = []
        for incr in self.directions:
            temp_flip = []
            x_pos = x + incr[0]
            y_pos = y + incr[1]
            while 0 <= x_pos < self.x_max and 0 <= y_pos < self.y_max:
                if board[x_pos][y_pos] == ".":
                    break
                if board[x_pos][y_pos] == color:
                    flipped_stones += temp_flip
                    break
                temp_flip.append((x_pos, y_pos))
                x_pos += incr[0]
                y_pos += incr[1]
        return flipped_stones

class GeminiBot:
    def __init__(self, max_depth=6, time_limit=4.9):
        self.white = "O"
        self.black = "@"
        self.empty = "."
        self.directions = [
            (-1, -1), (-1, 0), (-1, 1),
            (0, -1),           (0, 1),
            (1, -1),  (1, 0),  (1, 1),
        ]
        self.opposite_color = {self.black: self.white, self.white: self.black}
        self.max_depth = max_depth
        self.time_limit = time_limit

        rng = random.Random(20261208)
        self.zobrist = {
            self.black: [[rng.getrandbits(64) for _ in range(8)] for _ in range(8)],
            self.white: [[rng.getrandbits(64) for _ in range(8)] for _ in range(8)],
        }
        self.side_hash = rng.getrandbits(64)
        self.tt = {}  # hash -> (depth, value, flag, best_move)

        # Classic 8x8 positional weights (corners high, X-squares/C-squares penalized)
        self.pos_weights = [
            [120, -25,  20,   5,   5,  20, -25, 120],
            [-25, -45,  -5,  -5,  -5,  -5, -45, -25],
            [ 20,  -5,  15,   3,   3,  15,  -5,  20],
            [  5,  -5,   3,   2,   2,   3,  -5,   5],
            [  5,  -5,   3,   2,   2,   3,  -5,   5],
            [ 20,  -5,  15,   3,   3,  15,  -5,  20],
            [-25, -45,  -5,  -5,  -5,  -5, -45, -25],
            [120, -25,  20,   5,   5,  20, -25, 120],
        ]

    def best_strategy(self, board, color):
        self.x_max = len(board)
        self.y_max = len(board[0])
        color = self.black if color in ("#000000", self.black) else self.white

        moves = self.find_moves(board, color)
        if not moves:
            return None, 0
        if len(moves) == 1:
            return next(iter(moves)), 0

        empties = self.count_empties(board)
        # Solve exact disc count near the end of the game
        target_depth = empties if empties <= 10 else min(self.max_depth, empties)

        start_time = time.perf_counter()
        root_hash = self.hash_board(board, color)
        best_move = next(iter(moves))
        best_val = float("-inf")

        # Iterative deepening with TT best-move ordering
        for depth in range(1, target_depth + 1):
            if depth > 1 and (time.perf_counter() - start_time) > self.time_limit:
                break
            try:
                val, move = self._search_root(board, color, depth, root_hash, moves, start_time)
                if move is not None:
                    best_move, best_val = move, val
            except TimeoutError:
                break

        return best_move, 0

    def _search_root(self, board, color, depth, board_hash, moves, start_time):
        alpha, beta = float("-inf"), float("inf")
        best_val = float("-inf")
        best_move = None

        ordered_moves = self._order_moves(board, color, moves, board_hash)
        for move in ordered_moves:
            if (time.perf_counter() - start_time) > self.time_limit:
                raise TimeoutError
            next_board, next_hash = self.make_move(board, color, move, moves[move], board_hash)
            val = -self._negamax(
                next_board,
                self.opposite_color[color],
                depth - 1,
                next_hash,
                -beta,
                -alpha,
                start_time,
            )
            if val > best_val:
                best_val = val
                best_move = move
            if val > alpha:
                alpha = val

        return best_val, best_move

    def _negamax(self, board, color, depth, board_hash, alpha, beta, start_time):
        if (time.perf_counter() - start_time) > self.time_limit:
            raise TimeoutError

        old_alpha = alpha
        tt_move = None
        entry = self.tt.get(board_hash)
        if entry is not None:
            c_depth, c_val, c_flag, tt_move = entry
            if c_depth >= depth:
                if c_flag == "EXACT":
                    return c_val
                if c_flag == "LOWER":
                    alpha = max(alpha, c_val)
                elif c_flag == "HIGHER":
                    beta = min(beta, c_val)
                if alpha >= beta:
                    return c_val

        opp = self.opposite_color[color]
        moves = self.find_moves(board, color)
        opp_moves = self.find_moves(board, opp)

        if not moves and not opp_moves:
            return self._terminal_value(board, color)

        if not moves:
            return -self._negamax(board, opp, depth, board_hash ^ self.side_hash, -beta, -alpha, start_time)

        if depth <= 0:
            return self._evaluate(board, color, moves, opp_moves)

        best_val = float("-inf")
        best_move = None
        ordered_moves = self._order_moves(board, color, moves, board_hash, tt_move)

        for move in ordered_moves:
            next_board, next_hash = self.make_move(board, color, move, moves[move], board_hash)
            val = -self._negamax(next_board, opp, depth - 1, next_hash, -beta, -alpha, start_time)
            if val > best_val:
                best_val = val
                best_move = move
            if val > alpha:
                alpha = val
            if alpha >= beta:
                break

        if best_val <= old_alpha:
            flag = "HIGHER"
        elif best_val >= beta:
            flag = "LOWER"
        else:
            flag = "EXACT"
        self.tt[board_hash] = (depth, best_val, flag, best_move)
        return best_val

    def _order_moves(self, board, color, moves, board_hash, tt_move=None):
        def priority(mv):
            if mv == tt_move:
                return 10_000
            r, c = mv
            score = 0
            if self.x_max == 8 and self.y_max == 8:
                score += self.pos_weights[r][c]
            # Prefer moves flipping fewer discs in midgame to limit opponent replies
            score -= len(moves[mv]) * 2
            return score

        return sorted(moves.keys(), key=priority, reverse=True)

    def _evaluate(self, board, color, my_moves, opp_moves):
        opp = self.opposite_color[color]
        empties = self.count_empties(board)
        my_discs = 0
        opp_discs = 0
        pos_score = 0

        for r in range(self.x_max):
            for c in range(self.y_max):
                cell = board[r][c]
                if cell == color:
                    my_discs += 1
                    if self.x_max == 8 and self.y_max == 8:
                        w = self.pos_weights[r][c]
                        # Relax X-square penalty once adjacent corner is owned
                        if w < -20 and self._adjacent_corner_owned(board, r, c, color):
                            w = 15
                        pos_score += w
                elif cell == opp:
                    opp_discs += 1
                    if self.x_max == 8 and self.y_max == 8:
                        w = self.pos_weights[r][c]
                        if w < -20 and self._adjacent_corner_owned(board, r, c, opp):
                            w = 15
                        pos_score -= w

        # Mobility matters heavily in midgame
        mob_denom = len(my_moves) + len(opp_moves)
        mobility = 100.0 * (len(my_moves) - len(opp_moves)) / mob_denom if mob_denom else 0.0

        # Disc parity matters most in the endgame
        disc_denom = my_discs + opp_discs
        parity = 100.0 * (my_discs - opp_discs) / disc_denom if disc_denom else 0.0
        parity_weight = 4.0 if empties <= 14 else 0.35

        return pos_score + 2.5 * mobility + parity_weight * parity

    def _adjacent_corner_owned(self, board, r, c, color):
        corners = [(0, 0), (0, self.y_max - 1), (self.x_max - 1, 0), (self.x_max - 1, self.y_max - 1)]
        for cr, cc in corners:
            if abs(cr - r) <= 1 and abs(cc - c) <= 1 and board[cr][cc] == color:
                return True
        return False

    def _terminal_value(self, board, color):
        opp = self.opposite_color[color]
        diff = sum(
            1 if cell == color else (-1 if cell == opp else 0)
            for row in board
            for cell in row
        )
        if diff > 0:
            return 100_000 + diff
        if diff < 0:
            return -100_000 + diff
        return 0

    def count_empties(self, board):
        return sum(1 for row in board for cell in row if cell == self.empty)

    def hash_board(self, board, color):
        h = 0
        for r in range(self.x_max):
            for c in range(self.y_max):
                cell = board[r][c]
                if cell in self.zobrist:
                    h ^= self.zobrist[cell][r][c]
        if color == self.white:
            h ^= self.side_hash
        return h

    def make_move(self, board, color, move, flipped, board_hash):
        opp = self.opposite_color[color]
        new_board = [row[:] for row in board]
        h = board_hash

        for r, c in flipped:
            new_board[r][c] = color
            h ^= self.zobrist[opp][r][c] ^ self.zobrist[color][r][c]

        mr, mc = move
        new_board[mr][mc] = color
        h ^= self.zobrist[color][mr][mc] ^ self.side_hash
        return new_board, h

    def find_moves(self, board, color):
        moves = {}
        for r in range(self.x_max):
            for c in range(self.y_max):
                if board[r][c] != self.empty:
                    continue
                flipped = self.find_flipped(board, r, c, color)
                if flipped:
                    moves[(r, c)] = flipped
        return moves

    def find_flipped(self, board, r, c, color):
        if board[r][c] != self.empty:
            return []
        opp = self.opposite_color[color]
        flipped = []
        for dr, dc in self.directions:
            line = []
            nr, nc = r + dr, c + dc
            while 0 <= nr < self.x_max and 0 <= nc < self.y_max:
                cell = board[nr][nc]
                if cell == self.empty:
                    break
                if cell == opp:
                    line.append((nr, nc))
                elif cell == color:
                    if line:
                        flipped.extend(line)
                    break
                nr += dr
                nc += dc
        return flipped