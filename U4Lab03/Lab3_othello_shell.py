# Name:
# Date:

"""
plans:
- "cache" or lookup table the minimax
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
        rng = random.Random(159814) # rando seed
        self.zombrist_lookup = {
            self.black: [[rng.getrandbits(64) for _ in range(8)] for _ in range(8)],
            self.white: [[rng.getrandbits(64) for _ in range(8)] for _ in range(8)]
        }
        self.player_to_move = rng.getrandbits(64)
        self.lookup = {}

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
        curr_max_value = -99999
        # call minimax
        for move in self.find_moves(board, color):
            new_board, new_hash = self.make_move(board, color, move, self.find_flipped(board, move[0], move[1], color), hashed_board)
            val = self.minimax(new_board, self.opposite_color[color], 3, new_hash)
            if val > curr_max_value:
                curr_max_move = move
                curr_max_value = val

        return curr_max_move, 0

    """
    implmement later?

    def negamax(self, board, color, search_depth):
        # returns best "value"
        return 1
    def make_key(self, board, color):
        # hashes the board
        return 1
    """

    def hash_board(self, board, color):
        h = 0
        
        for x in range(self.x_max):
            for y in range(self.y_max):
                if (square:=board[x][y]) in self.zombrist_lookup:
                    h ^= self.zombrist_lookup[square][x][y]

        if color == self.white: # the 2nd player
            h ^= self.player_to_move

        return h

    def minimax(self, board, color, search_depth, board_hash):
        # returns best "value"

        # return hashed already
        if board_hash in self.lookup:
            cached_depth, cached_val = self.lookup[board_hash]
            if cached_depth >= search_depth:
                return cached_val

        # no more moves for me
        if self.stones_left(board) == 0:
            return self.score(board, color) if color == self.me else self.score(board, self.opposite_color[color])

        moves = self.find_moves(board, color)

        if len(list(moves)) == 0:
            opp_moves = self.find_moves(board, self.opposite_color[color])
            if len(list(opp_moves)) == 0:
                return self.score(board, color) if color == self.me else self.score(board, self.opposite_color[color])
            # if current player has no moves, call minimax for opponent
            new_hash = board_hash ^ self.player_to_move
            return self.minimax(board, self.opposite_color[color], search_depth-1, new_hash)

        if search_depth <= 0:
            val = self.evaluate(board, color, moves) if color == self.me else self.evaluate(board, self.opposite_color[color], moves)
            self.lookup[board_hash] = (0, val)
            return val

        # actual algo
        if self.me == color: # if it is us, we are maximizing
            value = -999999
            for move in self.find_moves(board, color):
                # make the move
                flipped = self.find_flipped(board, move[0], move[1], color)
                resulting_board, new_hash = self.make_move(board, color, move, flipped, board_hash)
                new_eval = self.minimax(resulting_board, self.opposite_color[color], search_depth-1, new_hash)
                value = max(value, new_eval)
        else: # opponents move
            value = 999999
            for move in self.find_moves(board, color):
                flipped = self.find_flipped(board, move[0], move[1], color)
                resulting_board, new_hash = self.make_move(board, color, move, flipped, board_hash)
                new_eval = self.minimax(resulting_board, self.opposite_color[color], search_depth-1, new_hash)
                value = min(value, new_eval) 
        self.lookup[board_hash] = (search_depth, value)
        return value

    def alphabeta(self, board, color, search_depth, alpha, beta):
        # returns best "value" while also pruning
        pass

    def stones_left(self, board):
        # returns number of stones that can still be placed (empty spots)
        stones = 0
        for x in range(self.x_max):
            for y in range(self.y_max):
                if board[x][y] == ".":
                    stones += 1
        return stones

    def make_move(self, board: list, color, move, flipped: set, board_hash):
        # returns board that has been updated
        # board looks like [[BLACK< WHITE< BLACK]]
        opposite = self.opposite_color[color]
        board_copy = [col[:] for col in board]
        for flip in list(flipped):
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
            - take into account if the opponent can take it on their next turn too (deny corner)
        - how many moves can the opponent make vs my moves. (should be worth half points while evaling)
        - edges should be worth ~ 2 points more than just a normal flip?
        """

        my_moves = list(self.find_moves(board, color))
        opp_moves = list(self.find_moves(board, self.opposite_color[color]))

        return len(my_moves)-len(opp_moves)

    def score(self, board, color):
        # returns the score of the board
        me_moves = 0
        opp_moves = 0
        for x in range(len(board)):
            for y in range(len(board[0])):
                if board[x][y] == ".":
                    continue
                elif board[x][y] == color:
                    me_moves += 1
                else:
                    opp_moves += 1
        return me_moves-opp_moves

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