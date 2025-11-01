import pygame
import sys
import math
import copy
import os
from enum import Enum
from typing import List, Tuple, Optional, Dict

# Initialize Pygame
pygame.init()

# Constants
BOARD_SIZE = 640
SQUARE_SIZE = BOARD_SIZE // 8
WINDOW_WIDTH = 1200
WINDOW_HEIGHT = 800
FPS = 60

# Colors
WHITE = (240, 217, 181)
BLACK = (181, 136, 99)
HIGHLIGHT_COLOR = (127, 176, 105)
POSSIBLE_MOVE_COLOR = (159, 211, 199)
CHECK_COLOR = (255, 107, 107)
BACKGROUND_COLOR = (45, 52, 54)
PANEL_COLOR = (63, 70, 72)
BUTTON_COLOR = (116, 185, 255)
BUTTON_HOVER_COLOR = (74, 144, 226)
BUTTON_ACTIVE_COLOR = (45, 123, 221)
TEXT_COLOR = (255, 255, 255)
ACCENT_COLOR = (255, 206, 84)
LAST_MOVE_COLOR = (255, 235, 59, 120)
CAPTURE_HIGHLIGHT_COLOR = (244, 67, 54, 150)

class PieceType(Enum):
    PAWN = 'p'
    ROOK = 'r'
    KNIGHT = 'n'
    BISHOP = 'b'
    QUEEN = 'q'
    KING = 'k'

class Color(Enum):
    WHITE = 'white'
    BLACK = 'black'

class GameMode(Enum):
    HUMAN_VS_HUMAN = 'human'
    HUMAN_VS_AI = 'ai'

class Difficulty(Enum):
    BASIC = 1
    INTERMEDIATE = 2
    HARD = 3

class Move:
    def __init__(self, from_row: int, from_col: int, to_row: int, to_col: int, 
                 move_type: str = 'move', side: Optional[str] = None):
        self.from_row = from_row
        self.from_col = from_col
        self.to_row = to_row
        self.to_col = to_col
        self.type = move_type
        self.side = side

class Piece:
    def __init__(self, piece_type: PieceType, color: Color):
        self.type = piece_type
        self.color = color

    def __repr__(self):
        return f"{self.color.value}_{self.type.value}"

class ChessGame:
    def __init__(self):
        self.board = self.initialize_board()
        self.current_player = Color.WHITE
        self.game_mode = GameMode.HUMAN_VS_HUMAN
        self.ai_difficulty = Difficulty.BASIC
        self.selected_square = None
        self.possible_moves = []
        self.game_over = False
        self.last_move = None
        
        self.king_positions = {
            Color.WHITE: (7, 4),
            Color.BLACK: (0, 4)
        }
        
        self.castling_rights = {
            Color.WHITE: {'kingside': True, 'queenside': True},
            Color.BLACK: {'kingside': True, 'queenside': True}
        }
        
        self.en_passant_target = None
        
        self.piece_values = {
            PieceType.PAWN: 1,
            PieceType.KNIGHT: 3,
            PieceType.BISHOP: 3,
            PieceType.ROOK: 5,
            PieceType.QUEEN: 9,
            PieceType.KING: 100
        }

    def initialize_board(self) -> List[List[Optional[Piece]]]:
        board = [[None for _ in range(8)] for _ in range(8)]
        
        # Place pawns
        for col in range(8):
            board[1][col] = Piece(PieceType.PAWN, Color.BLACK)
            board[6][col] = Piece(PieceType.PAWN, Color.WHITE)
        
        # Place other pieces
        piece_order = [PieceType.ROOK, PieceType.KNIGHT, PieceType.BISHOP, 
                       PieceType.QUEEN, PieceType.KING, PieceType.BISHOP, 
                       PieceType.KNIGHT, PieceType.ROOK]
        
        for col in range(8):
            board[0][col] = Piece(piece_order[col], Color.BLACK)
            board[7][col] = Piece(piece_order[col], Color.WHITE)
        
        return board

    def get_piece_at(self, row: int, col: int) -> Optional[Piece]:
        if 0 <= row < 8 and 0 <= col < 8:
            return self.board[row][col]
        return None

    def is_valid_square(self, row: int, col: int) -> bool:
        return 0 <= row < 8 and 0 <= col < 8

    def get_possible_moves(self, row: int, col: int) -> List[Move]:
        piece = self.get_piece_at(row, col)
        if not piece:
            return []
        
        moves = []
        
        if piece.type == PieceType.PAWN:
            moves = self.get_pawn_moves(row, col, piece.color)
        elif piece.type == PieceType.ROOK:
            moves = self.get_rook_moves(row, col, piece.color)
        elif piece.type == PieceType.KNIGHT:
            moves = self.get_knight_moves(row, col, piece.color)
        elif piece.type == PieceType.BISHOP:
            moves = self.get_bishop_moves(row, col, piece.color)
        elif piece.type == PieceType.QUEEN:
            moves = self.get_queen_moves(row, col, piece.color)
        elif piece.type == PieceType.KING:
            moves = self.get_king_moves(row, col, piece.color)
        
        # Filter moves that would leave king in check
        return [move for move in moves if not self.would_be_in_check(move)]

    def get_pawn_moves(self, row: int, col: int, color: Color) -> List[Move]:
        moves = []
        direction = -1 if color == Color.WHITE else 1
        start_row = 6 if color == Color.WHITE else 1
        
        # Forward move
        if self.is_valid_square(row + direction, col) and not self.get_piece_at(row + direction, col):
            moves.append(Move(row, col, row + direction, col))
            
            # Double move from start
            if row == start_row and not self.get_piece_at(row + 2 * direction, col):
                moves.append(Move(row, col, row + 2 * direction, col))
        
        # Captures
        for delta_col in [-1, 1]:
            new_row = row + direction
            new_col = col + delta_col
            
            if self.is_valid_square(new_row, new_col):
                target = self.get_piece_at(new_row, new_col)
                if target and target.color != color:
                    moves.append(Move(row, col, new_row, new_col, 'capture'))
                
                # En passant
                if (self.en_passant_target and 
                    self.en_passant_target[0] == new_row and 
                    self.en_passant_target[1] == new_col):
                    moves.append(Move(row, col, new_row, new_col, 'enpassant'))
        
        return moves

    def get_rook_moves(self, row: int, col: int, color: Color) -> List[Move]:
        moves = []
        directions = [(0, 1), (0, -1), (1, 0), (-1, 0)]
        
        for delta_row, delta_col in directions:
            for i in range(1, 8):
                new_row = row + i * delta_row
                new_col = col + i * delta_col
                
                if not self.is_valid_square(new_row, new_col):
                    break
                
                target = self.get_piece_at(new_row, new_col)
                if not target:
                    moves.append(Move(row, col, new_row, new_col))
                else:
                    if target.color != color:
                        moves.append(Move(row, col, new_row, new_col, 'capture'))
                    break
        
        return moves

    def get_knight_moves(self, row: int, col: int, color: Color) -> List[Move]:
        moves = []
        knight_moves = [(-2, -1), (-2, 1), (-1, -2), (-1, 2), (1, -2), (1, 2), (2, -1), (2, 1)]
        
        for delta_row, delta_col in knight_moves:
            new_row = row + delta_row
            new_col = col + delta_col
            
            if self.is_valid_square(new_row, new_col):
                target = self.get_piece_at(new_row, new_col)
                if not target:
                    moves.append(Move(row, col, new_row, new_col))
                elif target.color != color:
                    moves.append(Move(row, col, new_row, new_col, 'capture'))
        
        return moves

    def get_bishop_moves(self, row: int, col: int, color: Color) -> List[Move]:
        moves = []
        directions = [(1, 1), (1, -1), (-1, 1), (-1, -1)]
        
        for delta_row, delta_col in directions:
            for i in range(1, 8):
                new_row = row + i * delta_row
                new_col = col + i * delta_col
                
                if not self.is_valid_square(new_row, new_col):
                    break
                
                target = self.get_piece_at(new_row, new_col)
                if not target:
                    moves.append(Move(row, col, new_row, new_col))
                else:
                    if target.color != color:
                        moves.append(Move(row, col, new_row, new_col, 'capture'))
                    break
        
        return moves

    def get_queen_moves(self, row: int, col: int, color: Color) -> List[Move]:
        return (self.get_rook_moves(row, col, color) + 
                self.get_bishop_moves(row, col, color))

    def get_king_moves(self, row: int, col: int, color: Color) -> List[Move]:
        moves = []
        directions = [(0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)]
        
        for delta_row, delta_col in directions:
            new_row = row + delta_row
            new_col = col + delta_col
            
            if self.is_valid_square(new_row, new_col):
                target = self.get_piece_at(new_row, new_col)
                if not target:
                    moves.append(Move(row, col, new_row, new_col))
                elif target.color != color:
                    moves.append(Move(row, col, new_row, new_col, 'capture'))
        
        # Castling
        if self.castling_rights[color]['kingside'] and self.can_castle(color, 'kingside'):
            moves.append(Move(row, col, row, col + 2, 'castle', 'kingside'))
        
        if self.castling_rights[color]['queenside'] and self.can_castle(color, 'queenside'):
            moves.append(Move(row, col, row, col - 2, 'castle', 'queenside'))
        
        return moves

    def can_castle(self, color: Color, side: str) -> bool:
        row = 7 if color == Color.WHITE else 0
        
        if self.is_in_check(color):
            return False
        
        if side == 'kingside':
            # Check squares are empty
            if self.get_piece_at(row, 5) or self.get_piece_at(row, 6):
                return False
            # Check squares are not under attack
            return (not self.is_square_under_attack(row, 5, color) and 
                    not self.is_square_under_attack(row, 6, color))
        else:  # queenside
            # Check squares are empty
            if (self.get_piece_at(row, 1) or self.get_piece_at(row, 2) or 
                self.get_piece_at(row, 3)):
                return False
            # Check squares are not under attack
            return (not self.is_square_under_attack(row, 2, color) and 
                    not self.is_square_under_attack(row, 3, color))

    def is_in_check(self, color: Color) -> bool:
        king_row, king_col = self.king_positions[color]
        return self.is_square_under_attack(king_row, king_col, color)

    def is_square_under_attack(self, row: int, col: int, defending_color: Color) -> bool:
        attacking_color = Color.BLACK if defending_color == Color.WHITE else Color.WHITE
        
        for r in range(8):
            for c in range(8):
                piece = self.get_piece_at(r, c)
                if piece and piece.color == attacking_color:
                    moves = self.get_possible_moves_ignoring_check(r, c)
                    if any(move.to_row == row and move.to_col == col for move in moves):
                        return True
        
        return False

    def get_possible_moves_ignoring_check(self, row: int, col: int) -> List[Move]:
        piece = self.get_piece_at(row, col)
        if not piece:
            return []
        
        if piece.type == PieceType.PAWN:
            return self.get_pawn_moves(row, col, piece.color)
        elif piece.type == PieceType.ROOK:
            return self.get_rook_moves(row, col, piece.color)
        elif piece.type == PieceType.KNIGHT:
            return self.get_knight_moves(row, col, piece.color)
        elif piece.type == PieceType.BISHOP:
            return self.get_bishop_moves(row, col, piece.color)
        elif piece.type == PieceType.QUEEN:
            return self.get_queen_moves(row, col, piece.color)
        elif piece.type == PieceType.KING:
            # Return king moves without castling to avoid infinite recursion
            moves = []
            directions = [(0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)]
            
            for delta_row, delta_col in directions:
                new_row = row + delta_row
                new_col = col + delta_col
                
                if self.is_valid_square(new_row, new_col):
                    target = self.get_piece_at(new_row, new_col)
                    if not target:
                        moves.append(Move(row, col, new_row, new_col))
                    elif target.color != piece.color:
                        moves.append(Move(row, col, new_row, new_col, 'capture'))
            
            return moves
        
        return []

    def would_be_in_check(self, move: Move) -> bool:
        # Make temporary move
        original_piece = self.get_piece_at(move.to_row, move.to_col)
        moving_piece = self.get_piece_at(move.from_row, move.from_col)
        
        self.board[move.to_row][move.to_col] = moving_piece
        self.board[move.from_row][move.from_col] = None
        
        # Update king position temporarily if king moved
        original_king_pos = None
        if moving_piece.type == PieceType.KING:
            original_king_pos = self.king_positions[moving_piece.color]
            self.king_positions[moving_piece.color] = (move.to_row, move.to_col)
        
        in_check = self.is_in_check(moving_piece.color)
        
        # Restore board
        self.board[move.from_row][move.from_col] = moving_piece
        self.board[move.to_row][move.to_col] = original_piece
        
        if original_king_pos:
            self.king_positions[moving_piece.color] = original_king_pos
        
        return in_check

    def make_move(self, move: Move) -> bool:
        piece = self.get_piece_at(move.from_row, move.from_col)
        if not piece:
            return False
        
        # Store last move for highlighting
        self.last_move = move
        
        # Handle special moves
        if move.type == 'castle':
            self.handle_castling(move)
        elif move.type == 'enpassant':
            self.handle_en_passant(move)
        else:
            self.board[move.to_row][move.to_col] = piece
        
        self.board[move.from_row][move.from_col] = None
        
        # Update king position
        if piece.type == PieceType.KING:
            self.king_positions[piece.color] = (move.to_row, move.to_col)
            self.castling_rights[piece.color]['kingside'] = False
            self.castling_rights[piece.color]['queenside'] = False
        
        # Update castling rights for rook moves
        if piece.type == PieceType.ROOK:
            if move.from_col == 0:
                self.castling_rights[piece.color]['queenside'] = False
            elif move.from_col == 7:
                self.castling_rights[piece.color]['kingside'] = False
        
        # Handle en passant target
        self.en_passant_target = None
        if piece.type == PieceType.PAWN and abs(move.to_row - move.from_row) == 2:
            self.en_passant_target = (move.from_row + (move.to_row - move.from_row) // 2, move.from_col)
        
        # Handle pawn promotion (auto-promote to queen for simplicity)
        if piece.type == PieceType.PAWN and (move.to_row == 0 or move.to_row == 7):
            self.board[move.to_row][move.to_col] = Piece(PieceType.QUEEN, piece.color)
        
        # Switch players
        self.current_player = Color.BLACK if self.current_player == Color.WHITE else Color.WHITE
        
        # Check for game over
        if self.is_checkmate(self.current_player):
            self.game_over = True
            return True
        
        if self.is_stalemate(self.current_player):
            self.game_over = True
            return True
        
        return True

    def handle_castling(self, move: Move):
        color = self.current_player
        row = move.from_row
        rook_from_col = 7 if move.side == 'kingside' else 0
        rook_to_col = 5 if move.side == 'kingside' else 3
        
        # Move rook
        self.board[row][rook_to_col] = self.board[row][rook_from_col]
        self.board[row][rook_from_col] = None
        
        # Move king
        self.board[move.to_row][move.to_col] = self.board[move.from_row][move.from_col]

    def handle_en_passant(self, move: Move):
        captured_pawn_row = move.from_row
        captured_pawn_col = move.to_col
        
        self.board[move.to_row][move.to_col] = self.board[move.from_row][move.from_col]
        self.board[captured_pawn_row][captured_pawn_col] = None

    def get_all_possible_moves(self, color: Color) -> List[Move]:
        moves = []
        
        for row in range(8):
            for col in range(8):
                piece = self.get_piece_at(row, col)
                if piece and piece.color == color:
                    moves.extend(self.get_possible_moves(row, col))
        
        return moves

    def is_checkmate(self, color: Color) -> bool:
        if not self.is_in_check(color):
            return False
        return len(self.get_all_possible_moves(color)) == 0

    def is_stalemate(self, color: Color) -> bool:
        if self.is_in_check(color):
            return False
        return len(self.get_all_possible_moves(color)) == 0

    # AI Implementation using Minimax with Alpha-Beta Pruning (Optimized)
    def make_ai_move(self):
        if self.game_over:
            return
        
        depth = self.ai_difficulty.value
        best_move = self.minimax(depth, -float('inf'), float('inf'), True)
        
        if best_move['move']:
            self.make_move(best_move['move'])

    def minimax(self, depth: int, alpha: float, beta: float, maximizing: bool) -> Dict:
        if depth == 0:
            return {'score': self.evaluate_position(), 'move': None}
        
        moves = self.get_all_possible_moves(Color.BLACK if maximizing else Color.WHITE)
        
        if not moves:
            if self.is_in_check(Color.BLACK if maximizing else Color.WHITE):
                return {'score': -10000 if maximizing else 10000, 'move': None}
            return {'score': 0, 'move': None}  # Stalemate
        
        # Sort moves for better alpha-beta pruning (captures first, then other moves)
        moves = self.sort_moves(moves)
        
        # Limit the number of moves to consider for better performance
        if depth >= 2 and len(moves) > 15:
            moves = moves[:15]  # Only consider top 15 moves at deeper levels
        
        best_move = None
        
        if maximizing:
            max_eval = -float('inf')
            
            for i, move in enumerate(moves):
                # Make temporary move
                original_state = self.save_game_state()
                self.make_temporary_move(move)
                
                # Use reduced depth for moves beyond the first few at deeper levels
                search_depth = depth - 1
                if depth >= 3 and i > 5:
                    search_depth = max(1, depth - 2)
                
                eval_result = self.minimax(search_depth, alpha, beta, False)
                
                # Restore state
                self.restore_game_state(original_state)
                
                if eval_result['score'] > max_eval:
                    max_eval = eval_result['score']
                    best_move = move
                
                alpha = max(alpha, eval_result['score'])
                if beta <= alpha:
                    break  # Alpha-beta pruning
            
            return {'score': max_eval, 'move': best_move}
        else:
            min_eval = float('inf')
            
            for i, move in enumerate(moves):
                # Make temporary move
                original_state = self.save_game_state()
                self.make_temporary_move(move)
                
                # Use reduced depth for moves beyond the first few at deeper levels
                search_depth = depth - 1
                if depth >= 3 and i > 5:
                    search_depth = max(1, depth - 2)
                
                eval_result = self.minimax(search_depth, alpha, beta, True)
                
                # Restore state
                self.restore_game_state(original_state)
                
                if eval_result['score'] < min_eval:
                    min_eval = eval_result['score']
                    best_move = move
                
                beta = min(beta, eval_result['score'])
                if beta <= alpha:
                    break  # Alpha-beta pruning
            
            return {'score': min_eval, 'move': best_move}
    
    def sort_moves(self, moves: List[Move]) -> List[Move]:
        """Sort moves to improve alpha-beta pruning efficiency"""
        def move_priority(move):
            score = 0
            
            # Prioritize captures
            if move.type == 'capture':
                target = self.get_piece_at(move.to_row, move.to_col)
                if target:
                    score += self.piece_values[target.type] * 10
            
            # Prioritize moves to center
            center_distance = abs(move.to_row - 3.5) + abs(move.to_col - 3.5)
            score += (7 - center_distance) * 0.1
            
            # Prioritize pawn promotions
            moving_piece = self.get_piece_at(move.from_row, move.from_col)
            if (moving_piece and moving_piece.type == PieceType.PAWN and 
                (move.to_row == 0 or move.to_row == 7)):
                score += 50
            
            return score
        
        return sorted(moves, key=move_priority, reverse=True)

    def evaluate_position(self) -> float:
        score = 0
        
        for row in range(8):
            for col in range(8):
                piece = self.get_piece_at(row, col)
                if piece:
                    piece_value = self.piece_values[piece.type]
                    position_value = self.get_position_value(piece.type, row, col, piece.color)
                    total_value = piece_value + position_value
                    
                    if piece.color == Color.BLACK:
                        score += total_value
                    else:
                        score -= total_value
        
        # Add mobility bonus
        black_moves = len(self.get_all_possible_moves(Color.BLACK))
        white_moves = len(self.get_all_possible_moves(Color.WHITE))
        score += (black_moves - white_moves) * 0.1
        
        return score

    def get_position_value(self, piece_type: PieceType, row: int, col: int, color: Color) -> float:
        position_tables = {
            PieceType.PAWN: [
                [0, 0, 0, 0, 0, 0, 0, 0],
                [50, 50, 50, 50, 50, 50, 50, 50],
                [10, 10, 20, 30, 30, 20, 10, 10],
                [5, 5, 10, 25, 25, 10, 5, 5],
                [0, 0, 0, 20, 20, 0, 0, 0],
                [5, -5, -10, 0, 0, -10, -5, 5],
                [5, 10, 10, -20, -20, 10, 10, 5],
                [0, 0, 0, 0, 0, 0, 0, 0]
            ],
            PieceType.KNIGHT: [
                [-50, -40, -30, -30, -30, -30, -40, -50],
                [-40, -20, 0, 0, 0, 0, -20, -40],
                [-30, 0, 10, 15, 15, 10, 0, -30],
                [-30, 5, 15, 20, 20, 15, 5, -30],
                [-30, 0, 15, 20, 20, 15, 0, -30],
                [-30, 5, 10, 15, 15, 10, 5, -30],
                [-40, -20, 0, 5, 5, 0, -20, -40],
                [-50, -40, -30, -30, -30, -30, -40, -50]
            ],
            PieceType.BISHOP: [
                [-20, -10, -10, -10, -10, -10, -10, -20],
                [-10, 0, 0, 0, 0, 0, 0, -10],
                [-10, 0, 5, 10, 10, 5, 0, -10],
                [-10, 5, 5, 10, 10, 5, 5, -10],
                [-10, 0, 10, 10, 10, 10, 0, -10],
                [-10, 10, 10, 10, 10, 10, 10, -10],
                [-10, 5, 0, 0, 0, 0, 5, -10],
                [-20, -10, -10, -10, -10, -10, -10, -20]
            ]
        }
        
        if piece_type not in position_tables:
            return 0
        
        table = position_tables[piece_type]
        adjusted_row = 7 - row if color == Color.WHITE else row
        return table[adjusted_row][col] * 0.01

    def save_game_state(self) -> Dict:
        return {
            'board': copy.deepcopy(self.board),
            'current_player': self.current_player,
            'king_positions': copy.deepcopy(self.king_positions),
            'castling_rights': copy.deepcopy(self.castling_rights),
            'en_passant_target': self.en_passant_target
        }

    def restore_game_state(self, state: Dict):
        self.board = state['board']
        self.current_player = state['current_player']
        self.king_positions = state['king_positions']
        self.castling_rights = state['castling_rights']
        self.en_passant_target = state['en_passant_target']

    def make_temporary_move(self, move: Move):
        piece = self.get_piece_at(move.from_row, move.from_col)
        
        if move.type == 'castle':
            self.handle_castling(move)
        elif move.type == 'enpassant':
            self.handle_en_passant(move)
        else:
            self.board[move.to_row][move.to_col] = piece
        
        self.board[move.from_row][move.from_col] = None
        
        if piece.type == PieceType.KING:
            self.king_positions[piece.color] = (move.to_row, move.to_col)
        
        self.current_player = Color.BLACK if self.current_player == Color.WHITE else Color.WHITE

class Button:
    def __init__(self, x, y, width, height, text, font, active=False):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.font = font
        self.active = active
        self.hovered = False
        
    def draw(self, screen):
        # Choose color based on state
        if self.active:
            color = BUTTON_ACTIVE_COLOR
        elif self.hovered:
            color = BUTTON_HOVER_COLOR
        else:
            color = BUTTON_COLOR
            
        # Draw button background with rounded corners effect
        pygame.draw.rect(screen, color, self.rect, border_radius=8)
        pygame.draw.rect(screen, TEXT_COLOR, self.rect, 2, border_radius=8)
        
        # Draw button text
        text_surface = self.font.render(self.text, True, TEXT_COLOR)
        text_rect = text_surface.get_rect(center=self.rect.center)
        screen.blit(text_surface, text_rect)
    
    def handle_event(self, event):
        if event.type == pygame.MOUSEMOTION:
            self.hovered = self.rect.collidepoint(event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if self.rect.collidepoint(event.pos):
                return True
        return False

class ChessUI:
    def __init__(self):
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("Professional Chess Game")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 32)
        self.large_font = pygame.font.Font(None, 48)
        self.title_font = pygame.font.Font(None, 64)
        
        self.game = ChessGame()
        self.board_offset_x = 50
        self.board_offset_y = 100
        
        # Load chess piece images
        self.piece_images = self.load_piece_images()
        
        # UI state
        self.show_menu = True
        self.ai_thinking = False
        
        # Create buttons
        self.create_buttons()
        
        self.selected_mode = GameMode.HUMAN_VS_HUMAN
        self.selected_difficulty = Difficulty.BASIC

    def create_buttons(self):
        self.buttons = {}
        
        # Menu buttons
        button_width = 300
        button_height = 60
        start_x = (WINDOW_WIDTH - button_width) // 2
        start_y = 250
        spacing = 80
        
        self.buttons['human_vs_human'] = Button(
            start_x, start_y, button_width, button_height,
            "Human vs Human", self.font, True
        )
        
        self.buttons['human_vs_ai'] = Button(
            start_x, start_y + spacing, button_width, button_height,
            "Human vs AI", self.font
        )
        
        # Difficulty buttons (smaller)
        diff_button_width = 90
        diff_button_height = 40
        diff_start_x = start_x + (button_width - (3 * diff_button_width + 2 * 10)) // 2
        diff_y = start_y + 2 * spacing
        
        self.buttons['difficulty_basic'] = Button(
            diff_start_x, diff_y, diff_button_width, diff_button_height,
            "Basic", self.font, True
        )
        
        self.buttons['difficulty_medium'] = Button(
            diff_start_x + diff_button_width + 10, diff_y, diff_button_width, diff_button_height,
            "Medium", self.font
        )
        
        self.buttons['difficulty_hard'] = Button(
            diff_start_x + 2 * (diff_button_width + 10), diff_y, diff_button_width, diff_button_height,
            "Hard", self.font
        )
        
        # Start game button
        self.buttons['start_game'] = Button(
            start_x, start_y + 3 * spacing, button_width, button_height,
            "Start Game", self.font
        )
        
        # In-game buttons - perfectly aligned and centered
        game_button_width = 200
        game_button_height = 50
        panel_width = WINDOW_WIDTH - 700  # Side panel width (500px)
        game_x = 700 + (panel_width - game_button_width) // 2  # Center in panel
        game_y_start = 350  # Start below game status info
        game_button_spacing = 20
        
        self.buttons['new_game'] = Button(
            game_x, game_y_start, game_button_width, game_button_height,
            "New Game", self.font
        )
        
        self.buttons['main_menu'] = Button(
            game_x, game_y_start + game_button_height + game_button_spacing, 
            game_button_width, game_button_height,
            "Main Menu", self.font
        )

    def load_piece_images(self) -> Dict[str, pygame.Surface]:
        # Create a dictionary to store piece images
        piece_images = {}
        
        # Define piece mappings for your naming convention
        piece_files = {
            'black_king': 'images/king.png',
            'black_queen': 'images/queen.png',
            'black_rook': 'images/rook.png',
            'black_bishop': 'images/bishop.png',
            'black_knight': 'images/knight.png',
            'black_pawn': 'images/pawn.png',
            'white_king': 'images/wking.png',
            'white_queen': 'images/wqueen.png',
            'white_rook': 'images/wrook.png',
            'white_bishop': 'images/wbishop.png',
            'white_knight': 'images/wknight.png',
            'white_pawn': 'images/wpawn.png'
        }
        
        # Try to load images
        try:
            for piece_key, filename in piece_files.items():
                if os.path.exists(filename):
                    img = pygame.image.load(filename)
                    # Scale the image to fit the square
                    img = pygame.transform.scale(img, (SQUARE_SIZE, SQUARE_SIZE))
                    piece_images[piece_key] = img
                else:
                    # Create text-based piece representation
                    surf = pygame.Surface((SQUARE_SIZE, SQUARE_SIZE), pygame.SRCALPHA)
                    color = piece_key.split('_')[0]
                    piece = piece_key.split('_')[1]
                    
                    # Create a circle background
                    circle_color = (240, 240, 240) if color == 'white' else (50, 50, 50)
                    pygame.draw.circle(surf, circle_color, (SQUARE_SIZE//2, SQUARE_SIZE//2), SQUARE_SIZE//2 - 5)
                    pygame.draw.circle(surf, (0, 0, 0), (SQUARE_SIZE//2, SQUARE_SIZE//2), SQUARE_SIZE//2 - 5, 2)
                    
                    # Add piece symbol
                    symbols = {
                        'king': '♔' if color == 'white' else '♚',
                        'queen': '♕' if color == 'white' else '♛',
                        'rook': '♖' if color == 'white' else '♜',
                        'bishop': '♗' if color == 'white' else '♝',
                        'knight': '♘' if color == 'white' else '♞',
                        'pawn': '♙' if color == 'white' else '♟'
                    }
                    
                    symbol = symbols.get(piece, piece[0].upper())
                    text_color = (0, 0, 0) if color == 'white' else (255, 255, 255)
                    
                    # Use larger font for chess symbols
                    symbol_font = pygame.font.Font(None, 48)
                    text = symbol_font.render(symbol, True, text_color)
                    text_rect = text.get_rect(center=(SQUARE_SIZE//2, SQUARE_SIZE//2))
                    surf.blit(text, text_rect)
                    
                    piece_images[piece_key] = surf
                    
        except Exception as e:
            print(f"Error loading piece images: {e}")
            # Create fallback pieces
            for piece_key in piece_files.keys():
                surf = pygame.Surface((SQUARE_SIZE, SQUARE_SIZE), pygame.SRCALPHA)
                color = piece_key.split('_')[0]
                piece = piece_key.split('_')[1]
                text_color = (255, 255, 255) if color == 'white' else (0, 0, 0)
                text = self.font.render(f"{color[0]}{piece[0]}", True, text_color)
                text_rect = text.get_rect(center=(SQUARE_SIZE//2, SQUARE_SIZE//2))
                surf.blit(text, text_rect)
                piece_images[piece_key] = surf
        
        return piece_images

    def get_piece_image(self, piece: Piece) -> pygame.Surface:
        color_str = 'white' if piece.color == Color.WHITE else 'black'
        piece_str = ''
        
        if piece.type == PieceType.PAWN:
            piece_str = 'pawn'
        elif piece.type == PieceType.ROOK:
            piece_str = 'rook'
        elif piece.type == PieceType.KNIGHT:
            piece_str = 'knight'
        elif piece.type == PieceType.BISHOP:
            piece_str = 'bishop'
        elif piece.type == PieceType.QUEEN:
            piece_str = 'queen'
        elif piece.type == PieceType.KING:
            piece_str = 'king'
        
        key = f"{color_str}_{piece_str}"
        return self.piece_images.get(key, None)

    def draw_board(self):
        # Draw background with gradient effect
        for y in range(WINDOW_HEIGHT):
            ratio = y / WINDOW_HEIGHT
            r = int(BACKGROUND_COLOR[0] * (1 - ratio * 0.3))
            g = int(BACKGROUND_COLOR[1] * (1 - ratio * 0.3))
            b = int(BACKGROUND_COLOR[2] * (1 - ratio * 0.3))
            pygame.draw.line(self.screen, (r, g, b), (0, y), (WINDOW_WIDTH, y))
        
        # Draw side panel
        panel_rect = pygame.Rect(700, 0, WINDOW_WIDTH - 700, WINDOW_HEIGHT)
        pygame.draw.rect(self.screen, PANEL_COLOR, panel_rect)
        pygame.draw.line(self.screen, ACCENT_COLOR, (700, 0), (700, WINDOW_HEIGHT), 3)
        
        # Draw chess board with shadow effect
        shadow_offset = 8
        shadow_rect = pygame.Rect(
            self.board_offset_x + shadow_offset, 
            self.board_offset_y + shadow_offset, 
            BOARD_SIZE, 
            BOARD_SIZE
        )
        pygame.draw.rect(self.screen, (0, 0, 0, 100), shadow_rect)
        
        # Draw board border
        border_rect = pygame.Rect(
            self.board_offset_x - 4, 
            self.board_offset_y - 4, 
            BOARD_SIZE + 8, 
            BOARD_SIZE + 8
        )
        pygame.draw.rect(self.screen, ACCENT_COLOR, border_rect, 4)
        
        # Draw chess board squares
        for row in range(8):
            for col in range(8):
                color = WHITE if (row + col) % 2 == 0 else BLACK
                rect = pygame.Rect(
                    self.board_offset_x + col * SQUARE_SIZE,
                    self.board_offset_y + row * SQUARE_SIZE,
                    SQUARE_SIZE,
                    SQUARE_SIZE
                )
                pygame.draw.rect(self.screen, color, rect)
        
        # Draw coordinates
        coord_font = pygame.font.Font(None, 20)
        for i in range(8):
            # File labels (a-h)
            label = coord_font.render(chr(97 + i), True, TEXT_COLOR)
            self.screen.blit(label, (self.board_offset_x + i * SQUARE_SIZE + SQUARE_SIZE - 15, 
                                    self.board_offset_y + 8 * SQUARE_SIZE + 10))
            
            # Rank labels (1-8)
            label = coord_font.render(str(8 - i), True, TEXT_COLOR)
            self.screen.blit(label, (self.board_offset_x - 25, 
                                    self.board_offset_y + i * SQUARE_SIZE + SQUARE_SIZE//2 - 5))
        
        # Highlight last move with professional animation
        if self.game.last_move:
            self.draw_last_move_highlight()
        
        # Highlight selected square with glow effect
        if self.game.selected_square:
            self.draw_selected_square_highlight()
        
        # Draw possible moves with different styles
        self.draw_possible_moves()
        
        # Highlight king if in check
        if self.game.is_in_check(self.game.current_player):
            self.draw_check_highlight()
        
        # Draw pieces
        for row in range(8):
            for col in range(8):
                piece = self.game.get_piece_at(row, col)
                if piece:
                    piece_img = self.get_piece_image(piece)
                    if piece_img:
                        # Add slight shadow effect to pieces
                        shadow_surface = piece_img.copy()
                        shadow_surface.fill((0, 0, 0, 100), special_flags=pygame.BLEND_RGBA_MULT)
                        self.screen.blit(shadow_surface, 
                                       (self.board_offset_x + col * SQUARE_SIZE + 2, 
                                        self.board_offset_y + row * SQUARE_SIZE + 2))
                        
                        self.screen.blit(piece_img,
                                       (self.board_offset_x + col * SQUARE_SIZE, 
                                        self.board_offset_y + row * SQUARE_SIZE))
        
        # Draw game info panel
        self.draw_game_info_panel()
        
        # Draw in-game buttons
        self.buttons['new_game'].draw(self.screen)
        self.buttons['main_menu'].draw(self.screen)

    def draw_last_move_highlight(self):
        """Draw highlight for the last move made"""
        move = self.game.last_move
        
        # Create semi-transparent surface
        highlight_surface = pygame.Surface((SQUARE_SIZE, SQUARE_SIZE), pygame.SRCALPHA)
        highlight_surface.fill(LAST_MOVE_COLOR)
        
        # From square
        from_rect = pygame.Rect(
            self.board_offset_x + move.from_col * SQUARE_SIZE,
            self.board_offset_y + move.from_row * SQUARE_SIZE,
            SQUARE_SIZE, SQUARE_SIZE
        )
        self.screen.blit(highlight_surface, from_rect.topleft)
        
        # To square
        to_rect = pygame.Rect(
            self.board_offset_x + move.to_col * SQUARE_SIZE,
            self.board_offset_y + move.to_row * SQUARE_SIZE,
            SQUARE_SIZE, SQUARE_SIZE
        )
        self.screen.blit(highlight_surface, to_rect.topleft)
        
        # Draw arrow from source to destination
        self.draw_move_arrow(move.from_row, move.from_col, move.to_row, move.to_col)

    def draw_move_arrow(self, from_row, from_col, to_row, to_col):
        """Draw an arrow showing the move direction"""
        start_x = self.board_offset_x + from_col * SQUARE_SIZE + SQUARE_SIZE // 2
        start_y = self.board_offset_y + from_row * SQUARE_SIZE + SQUARE_SIZE // 2
        end_x = self.board_offset_x + to_col * SQUARE_SIZE + SQUARE_SIZE // 2
        end_y = self.board_offset_y + to_row * SQUARE_SIZE + SQUARE_SIZE // 2
        
        # Calculate arrow properties
        dx = end_x - start_x
        dy = end_y - start_y
        length = math.sqrt(dx * dx + dy * dy)
        
        if length > 20:  # Only draw if move is significant
            # Normalize direction
            dx /= length
            dy /= length
            
            # Adjust start and end points to avoid overlapping with pieces
            start_x += dx * 20
            start_y += dy * 20
            end_x -= dx * 20
            end_y -= dy * 20
            
            # Draw arrow line
            pygame.draw.line(self.screen, ACCENT_COLOR, (start_x, start_y), (end_x, end_y), 4)
            
            # Draw arrowhead
            arrow_length = 15
            arrow_angle = 0.5
            
            left_x = end_x - arrow_length * math.cos(math.atan2(dy, dx) - arrow_angle)
            left_y = end_y - arrow_length * math.sin(math.atan2(dy, dx) - arrow_angle)
            
            right_x = end_x - arrow_length * math.cos(math.atan2(dy, dx) + arrow_angle)
            right_y = end_y - arrow_length * math.sin(math.atan2(dy, dx) + arrow_angle)
            
            pygame.draw.polygon(self.screen, ACCENT_COLOR, 
                              [(end_x, end_y), (left_x, left_y), (right_x, right_y)])

    def draw_selected_square_highlight(self):
        """Draw glow effect for selected square"""
        row, col = self.game.selected_square
        rect = pygame.Rect(
            self.board_offset_x + col * SQUARE_SIZE,
            self.board_offset_y + row * SQUARE_SIZE,
            SQUARE_SIZE, SQUARE_SIZE
        )
        
        # Draw multiple concentric rectangles for glow effect
        for i in range(5):
            glow_color = (*HIGHLIGHT_COLOR, 255 - i * 40)
            glow_surface = pygame.Surface((SQUARE_SIZE + i * 4, SQUARE_SIZE + i * 4), pygame.SRCALPHA)
            pygame.draw.rect(glow_surface, glow_color, glow_surface.get_rect(), 2)
            self.screen.blit(glow_surface, (rect.x - i * 2, rect.y - i * 2))

    def draw_possible_moves(self):
        """Draw possible moves with different indicators"""
        for move in self.game.possible_moves:
            rect = pygame.Rect(
                self.board_offset_x + move.to_col * SQUARE_SIZE,
                self.board_offset_y + move.to_row * SQUARE_SIZE,
                SQUARE_SIZE, SQUARE_SIZE
            )
            
            if move.type == 'capture':
                # Draw capture indicator (red circle outline)
                center = rect.center
                pygame.draw.circle(self.screen, CAPTURE_HIGHLIGHT_COLOR, center, SQUARE_SIZE // 2 - 5, 4)
                pygame.draw.circle(self.screen, CAPTURE_HIGHLIGHT_COLOR, center, SQUARE_SIZE // 2 - 15, 2)
            elif move.type == 'castle':
                # Draw castle indicator (double circle)
                center = rect.center
                pygame.draw.circle(self.screen, POSSIBLE_MOVE_COLOR, center, 20, 3)
                pygame.draw.circle(self.screen, POSSIBLE_MOVE_COLOR, center, 10, 3)
            else:
                # Regular move (filled circle)
                center = rect.center
                pygame.draw.circle(self.screen, POSSIBLE_MOVE_COLOR, center, 12)

    def draw_check_highlight(self):
        """Draw check warning for the king"""
        king_pos = self.game.king_positions[self.game.current_player]
        rect = pygame.Rect(
            self.board_offset_x + king_pos[1] * SQUARE_SIZE,
            self.board_offset_y + king_pos[0] * SQUARE_SIZE,
            SQUARE_SIZE, SQUARE_SIZE
        )
        
        # Pulsing red highlight effect
        import time
        pulse = abs(math.sin(time.time() * 5)) * 0.7 + 0.3
        check_color = (*CHECK_COLOR, int(255 * pulse))
        
        check_surface = pygame.Surface((SQUARE_SIZE, SQUARE_SIZE), pygame.SRCALPHA)
        check_surface.fill(check_color)
        self.screen.blit(check_surface, rect.topleft)
        
        # Draw warning border
        pygame.draw.rect(self.screen, CHECK_COLOR, rect, 6)

    def draw_game_info_panel(self):
        """Draw the professional game information panel"""
        panel_x = 750  # Centered in side panel
        y_offset = 50
        
        # Title
        title = self.large_font.render("Game Status", True, ACCENT_COLOR)
        title_rect = title.get_rect(centerx=850)  # Center horizontally in panel
        title_rect.y = y_offset
        self.screen.blit(title, title_rect)
        y_offset += 70
        
        # Current player with visual indicator
        player_color = "White" if self.game.current_player == Color.WHITE else "Black"
        player_text = self.font.render(f"Turn: {player_color}", True, TEXT_COLOR)
        self.screen.blit(player_text, (panel_x, y_offset))
        
        # Draw colored indicator circle
        indicator_color = (255, 255, 255) if self.game.current_player == Color.WHITE else (50, 50, 50)
        pygame.draw.circle(self.screen, indicator_color, (panel_x + 140, y_offset + 15), 12)
        pygame.draw.circle(self.screen, TEXT_COLOR, (panel_x + 140, y_offset + 15), 12, 2)
        y_offset += 50
        
        # Game mode
        mode_text = f"Mode: {self.game.game_mode.value.replace('_', ' ').title()}"
        mode_surface = self.font.render(mode_text, True, TEXT_COLOR)
        self.screen.blit(mode_surface, (panel_x, y_offset))
        y_offset += 40
        
        # Difficulty if AI mode
        if self.game.game_mode == GameMode.HUMAN_VS_AI:
            diff_text = f"AI Level: {self.game.ai_difficulty.name.title()}"
            diff_surface = self.font.render(diff_text, True, TEXT_COLOR)
            self.screen.blit(diff_surface, (panel_x, y_offset))
            y_offset += 40
        
        # AI thinking indicator with animation
        if self.ai_thinking:
            dots = "." * (int(pygame.time.get_ticks() / 500) % 4)
            thinking_text = f"AI thinking{dots}"
            thinking_surface = self.font.render(thinking_text, True, ACCENT_COLOR)
            self.screen.blit(thinking_surface, (panel_x, y_offset))
            y_offset += 40
        
        # Check status
        if self.game.is_in_check(self.game.current_player):
            check_text = "CHECK!"
            check_surface = self.large_font.render(check_text, True, CHECK_COLOR)
            check_rect = check_surface.get_rect(centerx=850)
            check_rect.y = y_offset
            self.screen.blit(check_surface, check_rect)
            y_offset += 60
        
        # Game over message
        if self.game.game_over:
            if self.game.is_checkmate(self.game.current_player):
                winner = "Black" if self.game.current_player == Color.WHITE else "White"
                game_over_text = "CHECKMATE!"
                winner_text = f"{winner} Wins!"
            else:
                game_over_text = "STALEMATE!"
                winner_text = "Draw Game"
            
            game_over_surface = self.large_font.render(game_over_text, True, CHECK_COLOR)
            game_over_rect = game_over_surface.get_rect(centerx=850)
            game_over_rect.y = y_offset
            self.screen.blit(game_over_surface, game_over_rect)
            
            winner_surface = self.font.render(winner_text, True, ACCENT_COLOR)
            winner_rect = winner_surface.get_rect(centerx=850)
            winner_rect.y = y_offset + 55
            self.screen.blit(winner_surface, winner_rect)

    def draw_menu(self):
        """Draw the professional main menu"""
        # Animated background
        for y in range(0, WINDOW_HEIGHT, 2):
            ratio = y / WINDOW_HEIGHT
            wave = math.sin(y * 0.01 + pygame.time.get_ticks() * 0.002) * 0.1
            r = int(BACKGROUND_COLOR[0] * (1 - ratio * 0.3 + wave))
            g = int(BACKGROUND_COLOR[1] * (1 - ratio * 0.3 + wave))
            b = int(BACKGROUND_COLOR[2] * (1 - ratio * 0.3 + wave))
            pygame.draw.line(self.screen, (max(0, r), max(0, g), max(0, b)), (0, y), (WINDOW_WIDTH, y))
        
        # Title with shadow effect
        title_text = "PROFESSIONAL CHESS"
        title_shadow = self.title_font.render(title_text, True, (0, 0, 0))
        title_surface = self.title_font.render(title_text, True, ACCENT_COLOR)
        
        title_rect = title_surface.get_rect(center=(WINDOW_WIDTH // 2, 120))
        shadow_rect = title_rect.copy()
        shadow_rect.move_ip(3, 3)
        
        self.screen.blit(title_shadow, shadow_rect)
        self.screen.blit(title_surface, title_rect)
        
        # Subtitle
        subtitle = self.font.render("Choose your game mode", True, TEXT_COLOR)
        subtitle_rect = subtitle.get_rect(center=(WINDOW_WIDTH // 2, 170))
        self.screen.blit(subtitle, subtitle_rect)
        
        # Update button states
        self.buttons['human_vs_human'].active = (self.selected_mode == GameMode.HUMAN_VS_HUMAN)
        self.buttons['human_vs_ai'].active = (self.selected_mode == GameMode.HUMAN_VS_AI)
        
        # Draw mode selection buttons
        self.buttons['human_vs_human'].draw(self.screen)
        self.buttons['human_vs_ai'].draw(self.screen)
        
        # Draw difficulty selection (only if AI mode is selected)
        if self.selected_mode == GameMode.HUMAN_VS_AI:
            # Difficulty label
            diff_label = self.font.render("AI Difficulty:", True, TEXT_COLOR)
            diff_rect = diff_label.get_rect(center=(WINDOW_WIDTH // 2, 400))
            self.screen.blit(diff_label, diff_rect)
            
            # Update difficulty button states
            self.buttons['difficulty_basic'].active = (self.selected_difficulty == Difficulty.BASIC)
            self.buttons['difficulty_medium'].active = (self.selected_difficulty == Difficulty.INTERMEDIATE)
            self.buttons['difficulty_hard'].active = (self.selected_difficulty == Difficulty.HARD)
            
            # Draw difficulty buttons
            self.buttons['difficulty_basic'].draw(self.screen)
            self.buttons['difficulty_medium'].draw(self.screen)
            self.buttons['difficulty_hard'].draw(self.screen)
        
        # Draw start game button
        self.buttons['start_game'].draw(self.screen)
        
        # Draw decorative elements
        self.draw_menu_decorations()

    def draw_menu_decorations(self):
        """Draw decorative chess pieces around the menu"""
        import time
        t = time.time()
        
        # Floating chess pieces animation
        for i, piece_key in enumerate(['white_king', 'black_queen', 'white_knight', 'black_bishop']):
            if piece_key in self.piece_images:
                x = 100 + math.sin(t + i) * 30
                y = 200 + i * 100 + math.cos(t * 0.7 + i) * 20
                
                # Scale down the piece
                piece_img = pygame.transform.scale(self.piece_images[piece_key], (60, 60))
                alpha = int(128 + math.sin(t + i * 0.5) * 50)
                piece_img.set_alpha(alpha)
                
                self.screen.blit(piece_img, (x, y))
        
        # Right side decorations
        for i, piece_key in enumerate(['black_rook', 'white_pawn', 'black_knight', 'white_bishop']):
            if piece_key in self.piece_images:
                x = WINDOW_WIDTH - 160 + math.sin(t * 0.8 + i) * 25
                y = 200 + i * 100 + math.cos(t * 0.6 + i) * 15
                
                piece_img = pygame.transform.scale(self.piece_images[piece_key], (50, 50))
                alpha = int(100 + math.sin(t * 1.2 + i * 0.7) * 40)
                piece_img.set_alpha(alpha)
                
                self.screen.blit(piece_img, (x, y))

    def handle_menu_event(self, event):
        """Handle menu events with button system"""
        # Update all menu buttons
        for button_name, button in self.buttons.items():
            if button_name in ['human_vs_human', 'human_vs_ai', 'difficulty_basic', 
                             'difficulty_medium', 'difficulty_hard', 'start_game']:
                if button.handle_event(event):
                    if button_name == 'human_vs_human':
                        self.selected_mode = GameMode.HUMAN_VS_HUMAN
                    elif button_name == 'human_vs_ai':
                        self.selected_mode = GameMode.HUMAN_VS_AI
                    elif button_name == 'difficulty_basic':
                        self.selected_difficulty = Difficulty.BASIC
                    elif button_name == 'difficulty_medium':
                        self.selected_difficulty = Difficulty.INTERMEDIATE
                    elif button_name == 'difficulty_hard':
                        self.selected_difficulty = Difficulty.HARD
                    elif button_name == 'start_game':
                        self.start_game()
        
        return False

    def start_game(self):
        """Start a new game with selected settings"""
        self.game = ChessGame()
        self.game.game_mode = self.selected_mode
        self.game.ai_difficulty = self.selected_difficulty
        self.show_menu = False

    def handle_game_event(self, event):
        """Handle game events"""
        # Handle in-game buttons
        for button_name, button in self.buttons.items():
            if button_name in ['new_game', 'main_menu']:
                if button.handle_event(event):
                    if button_name == 'new_game':
                        self.start_game()
                    elif button_name == 'main_menu':
                        self.show_menu = True
        
        # Handle board interaction
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            # Check if click is on the board
            x, y = event.pos
            board_x = x - self.board_offset_x
            board_y = y - self.board_offset_y
            
            if 0 <= board_x < BOARD_SIZE and 0 <= board_y < BOARD_SIZE:
                col = board_x // SQUARE_SIZE
                row = board_y // SQUARE_SIZE
                
                # If a square is already selected, try to move
                if self.game.selected_square:
                    selected_row, selected_col = self.game.selected_square
                    
                    # Check if the move is valid
                    for move in self.game.possible_moves:
                        if move.to_row == row and move.to_col == col:
                            self.game.make_move(move)
                            self.game.selected_square = None
                            self.game.possible_moves = []
                            
                            # AI's turn if in AI mode
                            if (self.game.game_mode == GameMode.HUMAN_VS_AI and 
                                self.game.current_player == Color.BLACK and 
                                not self.game.game_over):
                                self.ai_thinking = True
                                # Use a timer to make AI move after a short delay
                                pygame.time.set_timer(pygame.USEREVENT, 500)
                            break
                    else:
                        # If clicked on a different piece of the same color, select it
                        piece = self.game.get_piece_at(row, col)
                        if piece and piece.color == self.game.current_player:
                            self.game.selected_square = (row, col)
                            self.game.possible_moves = self.game.get_possible_moves(row, col)
                        else:
                            self.game.selected_square = None
                            self.game.possible_moves = []
                else:
                    # Select a piece if it's the current player's
                    piece = self.game.get_piece_at(row, col)
                    if piece and piece.color == self.game.current_player:
                        self.game.selected_square = (row, col)
                        self.game.possible_moves = self.game.get_possible_moves(row, col)
        
        # Handle AI move timer
        if event.type == pygame.USEREVENT and self.ai_thinking:
            pygame.time.set_timer(pygame.USEREVENT, 0)  # Stop the timer
            self.game.make_ai_move()
            self.ai_thinking = False

    def run(self):
        """Main game loop"""
        running = True
        
        while running:
            # Handle events
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                
                if self.show_menu:
                    self.handle_menu_event(event)
                else:
                    self.handle_game_event(event)
            
            # Draw everything
            self.screen.fill(BACKGROUND_COLOR)
            
            if self.show_menu:
                self.draw_menu()
            else:
                self.draw_board()
            
            # Update the display
            pygame.display.flip()
            self.clock.tick(FPS)
        
        pygame.quit()
        sys.exit()

# Run the game
if __name__ == "__main__":
    chess_ui = ChessUI()
    chess_ui.run()