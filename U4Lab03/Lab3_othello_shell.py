# Name:
# Date:

"""
plans:
- implement and actual eval function
"""

import random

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

class Best_AI_bot:
    def __init__(self):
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
        self.eval_corner_amount = 1
        self.eval_diff_moves_amount = 1.5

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
        # first, hash the board and add it to the lookup
        hashed_board = self.hash_board(board, color)

        curr_max_move = None
        curr_max_value = float('-inf')
        # call minimax
        alpha, beta = float('-inf'), float('inf')
        for move, flipped in self.find_moves(board, color).items():
            new_board, new_hash = self.make_move(board, color, move, flipped, hashed_board)
            val = -self.negamax(new_board, self.opposite_color[color], 5, new_hash, -beta, -alpha)
            if val > curr_max_value:
                curr_max_move = move
                curr_max_value = val
                alpha = val
        print("cache hit: ", self.cache_hit)
        print("cache miss: ", self.cache_miss)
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

    def negamax(self, board, color, search_depth, board_hash, alpha, beta):
        # returns best "value"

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
            return self.score(board, color)

        moves = self.find_moves(board, color)

        if len(moves) == 0:
            opp_moves = self.find_moves(board, self.opposite_color[color])
            if len(opp_moves) == 0:
                return self.score(board, color)
            # if current player has no moves, call minimax for opponent
            new_hash = board_hash ^ self.player_to_move
            return -self.negamax(board, self.opposite_color[color], search_depth-1, new_hash, -beta, -alpha)

        if search_depth <= 0:
            val = self.evaluate(board, color, moves)
            self.lookup[board_hash] = (0, val, "EXACT")
            return val

        # actual algo - maximizing all the time
        value = float("-inf")
        for move, flipped in moves.items():
            # make the move
            resulting_board, new_hash = self.make_move(board, color, move, flipped, board_hash)
            new_eval = -self.negamax(resulting_board, self.opposite_color[color], search_depth-1, new_hash, -beta, -alpha)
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
        # look at diff between points
        score += self.eval_score_amount * self.score(board, color)

        # check if we have a corner
        for x in range(self.x_max):
            for y in range(self.y_max):
                if board[x][y] == color:
                    score += 10 * self.eval_corner_amount
                elif board[x][y] == self.opposite_color[color]:
                    score -= 10 * self.eval_corner_amount

        # check opponent moves
        opp_moves = self.find_moves(board, self.opposite_color[color])
        score += self.eval_diff_moves_amount * (len(possible_moves)-len(opp_moves))

        # check for an actual win.
        #if len(possible_moves)+len(opp_moves) == 0:
        #    print("possible win path detected. terminating........")
        #    board_score = self.score(board, color)
        #    if board_score > 0:
        #        return 99999
        #    elif board_score < 0:
        #        return -99999
        #    else:
        #        return 0

        return score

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