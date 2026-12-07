# Name:
# Date:
import random

class RandomPlayer:
   def __init__(self):
      self.white = "#ffffff" #"O"
      self.black = "#000000" #"X"
      self.directions = [[-1, -1], [-1, 0], [-1, 1], [0, -1], [0, 1], [1, -1], [1, 0], [1, 1]]
      self.opposite_color = {self.black: self.white, self.white: self.black}
      self.x_max = None
      self.y_max = None
      self.first_turn = True

   def convert_movenum_to_pos(self, board, i: int):
      return (i // len(board[0])), i % len(board[0])
      
   def best_strategy(self, board, color):
      # Terminal test: when there's no more possible move
      #                return (-1, -1), 0
      # returns best move
      # (column num, row num), 0
      moves = self.find_moves(board, color)
      if len(moves) == 0:
         return (-1, -1), 0
      rand = random.randint(0, len(moves)-1)
      moves_list = list(moves)
      move = moves_list[rand]
      self.first_turn = False
      return self.convert_movenum_to_pos(board, move), 0
      
     
   def find_moves(self, board, color):
      # finds all possible moves
      # returns a set, e.g., {0, 1, 2, 3, ...., 24} 
      # 0 5 10 15 20
      # 1 6 11 16 21
      # 2 7 12 17 22
      # 3 8 13 18 23
      # 4 9 14 19 24
      # if 2 has 'X', board = [['.', '.', 'X', '.', '.'], [col 2], .... ]
      symbol_to_find = "X" if color == self.black else "O"
      pos = None
      for x in range(len(board)):
         for y in range(len(board[0])):
            if board[x][y] == symbol_to_find:
               pos = (x, y)
      if pos is None:
         return set([x for x in range(25)])
      moves = set()
      for move_x, move_y in self.directions:
         x, y = pos[0] + move_x, pos[1] + move_y
         while 0 <= x < len(board) and 0 <= y < len(board[0]) and board[x][y] == ".":
            moves.add(x * len(board[0]) + y)
            x, y = x + move_x, y + move_y
      return moves

class CustomPlayer:

   def __init__(self):
      self.white = "#ffffff" #"O"
      self.black = "#000000" #"X"
      self.directions = [[-1, -1], [-1, 0], [-1, 1], [0, -1], [0, 1], [1, -1], [1, 0], [1, 1]]
      self.opposite_color = {self.black: self.white, self.white: self.black}
      self.x_max = None
      self.y_max = None
      self.first_turn = True

   def convert_movenum_to_pos(self, board, i: int):
      return (i // len(board[0]), i % len(board[0]))

   def best_strategy(self, board, color):
      self.current_player = color
      moves = self.find_moves(board, color)
      if len(moves) == 0:
         return (-1, -1), 0
      self.x_max = len(board)
      self.y_max = len(board[0])

      best_move, best_val = None, -9999999

      for move in moves:
         child = self.make_move(board, color, move)
         val = self.minimax(child, self.opposite_color[color], 5)
         if val > best_val:
            best_move, best_val = move, val
      self.first_turn = False
      return self.convert_movenum_to_pos(board, best_move), best_val

   def minimax(self, board, color, search_depth):
      # search_depth: start from 2
      # returns best "value"
      moves = self.find_moves(board, color)
      maximize = self.current_player == color

      if len(moves) == 0:
         return -999 if maximize else 999
      if search_depth == 0:
         return self.evaluate(board, self.current_player, self.find_moves(board, self.current_player))
      values = []
      for move in moves:
         value = self.minimax(self.make_move(board, color, move), self.opposite_color[color], search_depth-1)
         values.append(value)
      return max(values) if maximize else min(values)

   def negamax(self, board, color, search_depth):
      # returns best "value"
      return 1
      
   def alphabeta(self, board, color, search_depth, alpha, beta):
      moves = self.find_moves(board, color)
      pass

   def make_move(self, board, color, move):
      curr_symbol = "X" if color == self.black else "O"
      new = [col[:] for col in board]
      for x in range(len(new)):
         for y in range(len(new[0])):
            if new[x][y] == curr_symbol:
               new[x][y] = "#"
      x, y = divmod(move, len(new[0]))
      new[x][y] = curr_symbol
      return new

   def evaluate(self, board, color, possible_moves):
      opposite_moves = self.find_moves(board, self.opposite_color[color])
      return len(possible_moves) - 2*len(opposite_moves)

   def find_moves(self, board, color):
      symbol_to_find = "X" if color == self.black else "O"
      pos = None
      for x in range(len(board)):
         for y in range(len(board[0])):
            if board[x][y] == symbol_to_find:
               pos = (x, y)
      if pos is None:
         result = []
         for x in range(len(board)):
            for y in range(len(board[0])):
               if board[x][y] == ".":
                  result.append(x * len(board[0]) + y)

         return result
      moves = set()
      for move_x, move_y in self.directions:
         x, y = pos[0] + move_x, pos[1] + move_y
         while 0 <= x < len(board) and 0 <= y < len(board[0]) and board[x][y] == ".":
            moves.add(x * len(board[0]) + y)
            x, y = x + move_x, y + move_y
      return moves

