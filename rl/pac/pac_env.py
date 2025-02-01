import gym
from gym import spaces
import numpy as np
import random
import time
import sys
import os
import datetime
import math

from enum import IntEnum

# from decision_module import DecisionModule

###############################################################################
#                           Global / Helper Functions                         #
###############################################################################

def min_(a, b):
    return a if a < b else b

def max_(a, b):
    return a if a > b else b

###############################################################################
#                           Constants & Enums                                 #
###############################################################################

MAZE_ROWS = 31
MAZE_COLS = 28

# Directions (!!change)
class Directions(IntEnum):
    UP = 0
    LEFT = 1
    DOWN = 2
    RIGHT = 3
    NONE = 4
    
UP, LEFT, DOWN, RIGHT, NONE = 0, 1, 2, 3, 4
DIR_NAMES = ["up", "left", "down", "right", "none"]

DROW = [-1,  0,  1,  0,  0]
DCOL = [ 0, -1,  0,  1,  0]

# Game modes
PAUSED, SCATTER, CHASE = 0, 1, 2
MODE_NAMES = ["paused", "scatter", "chase"]

# Ghost colors
RED, PINK, CYAN, ORANGE = 0, 1, 2, 3
NUM_COLORS = 4

numActiveGhosts = 4

def ConfigNumActiveGhosts(n):
    global numActiveGhosts
    numActiveGhosts = n

# Game tuning
INIT_UPDATE_PERIOD = 12
LEVEL_DURATION = 960
LEVEL_PENALTY_DURATION = 240
INIT_MODE = SCATTER
MODE_DURATIONS = [255, 60, 180]  # paused=255, scatter=60, chase=180
INIT_LEVEL = 1
INIT_LIVES = 3

GHOST_HOUSE_EXIT_ROW = 12
GHOST_HOUSE_EXIT_COL = 13

# Ghost states
GHOST_TRAPPED_STEPS = [0, 5, 16, 32]
GHOST_FRIGHT_STEPS = 40

# Fruit
FRUIT_DURATION = 30
FRUIT_POINTS = 100
FRUIT_THRESHOLD1 = 174
FRUIT_THRESHOLD2 = 74

# Pellets
INIT_PELLET_COUNT = 244
ANGER_THRESHOLD1 = 20
ANGER_THRESHOLD2 = 10
PELLET_POINTS = 10
SUPER_PELLET_POINTS = 50
COMBO_MULTIPLIER = 200

# Locations
class EmptyLocation:
    row = 32
    col = 32
    dir = Directions.NONE



pacmanSpawnLoc = (23, 13, Directions.RIGHT)
fruitSpawnLoc  = (17, 13, Directions.NONE)
ghostSpawnLocs = [
    (11, 13, Directions.LEFT),   # red
    (13, 13, Directions.DOWN),   # pink
    (14, 11, Directions.UP),     # cyan
    (14, 15, Directions.UP),     # orange
]
ghostScatterTargets = [
    (-3, 25, Directions.NONE),   # red
    (-3, 2,  Directions.NONE),   # pink
    (31, 27, Directions.NONE),   # cyan
    (31, 0,  Directions.NONE),   # orange
]

# Maze data (walls & pellets) as bit arrays, just like the original example
initPellets = np.array([
    [ 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
    [ 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0],
    [ 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0],
    [ 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0],
    [ 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0],
    [ 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0],
    [ 0, 1, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 1, 0],
    [ 0, 1, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 1, 0],
    [ 0, 1, 1, 1, 1, 1, 1, 0, 0, 1, 1, 1, 1, 0, 0, 1, 1, 1, 1, 0, 0, 1, 1, 1, 1, 1, 1, 0],
    [ 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0],
    [ 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0],
    [ 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0],
    [ 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0],
    [ 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0],
    [ 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0],
    [ 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0],
    [ 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0],
    [ 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0],
    [ 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0],
    [ 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0],
    [ 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0],
    [ 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0],
    [ 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0],
    [ 0, 1, 1, 1, 0, 0, 1, 1, 1, 1, 1, 1, 1, 0, 0, 1, 1, 1, 1, 1, 1, 1, 0, 0, 1, 1, 1, 0],
    [ 0, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 0],
    [ 0, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 0],
    [ 0, 1, 1, 1, 1, 1, 1, 0, 0, 1, 1, 1, 1, 0, 0, 1, 1, 1, 1, 0, 0, 1, 1, 1, 1, 1, 1, 0],
    [ 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0],
    [ 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0],
    [ 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0],
    [ 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
])

initWalls = np.array([
    [ 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1],
    [ 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1],
    [ 1, 0, 1, 1, 1, 1, 0, 1, 1, 1, 1, 1, 0, 1, 1, 0, 1, 1, 1, 1, 1, 0, 1, 1, 1, 1, 0, 1],
    [ 1, 0, 1, 1, 1, 1, 0, 1, 1, 1, 1, 1, 0, 1, 1, 0, 1, 1, 1, 1, 1, 0, 1, 1, 1, 1, 0, 1],
    [ 1, 0, 1, 1, 1, 1, 0, 1, 1, 1, 1, 1, 0, 1, 1, 0, 1, 1, 1, 1, 1, 0, 1, 1, 1, 1, 0, 1],
    [ 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1],
    [ 1, 0, 1, 1, 1, 1, 0, 1, 1, 0, 1, 1, 1, 1, 1, 1, 1, 1, 0, 1, 1, 0, 1, 1, 1, 1, 0, 1],
    [ 1, 0, 1, 1, 1, 1, 0, 1, 1, 0, 1, 1, 1, 1, 1, 1, 1, 1, 0, 1, 1, 0, 1, 1, 1, 1, 0, 1],
    [ 1, 0, 0, 0, 0, 0, 0, 1, 1, 0, 0, 0, 0, 1, 1, 0, 0, 0, 0, 1, 1, 0, 0, 0, 0, 0, 0, 1],
    [ 1, 1, 1, 1, 1, 1, 0, 1, 1, 1, 1, 1, 0, 1, 1, 0, 1, 1, 1, 1, 1, 0, 1, 1, 1, 1, 1, 1],
    [ 1, 1, 1, 1, 1, 1, 0, 1, 1, 1, 1, 1, 0, 1, 1, 0, 1, 1, 1, 1, 1, 0, 1, 1, 1, 1, 1, 1],
    [ 1, 1, 1, 1, 1, 1, 0, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 0, 1, 1, 1, 1, 1, 1],
    [ 1, 1, 1, 1, 1, 1, 0, 1, 1, 0, 1, 1, 1, 1, 1, 1, 1, 1, 0, 1, 1, 0, 1, 1, 1, 1, 1, 1],
    [ 1, 1, 1, 1, 1, 1, 0, 1, 1, 0, 1, 1, 1, 1, 1, 1, 1, 1, 0, 1, 1, 0, 1, 1, 1, 1, 1, 1],
    [ 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1],
    [ 1, 1, 1, 1, 1, 1, 0, 1, 1, 0, 1, 1, 1, 1, 1, 1, 1, 1, 0, 1, 1, 0, 1, 1, 1, 1, 1, 1],
    [ 1, 1, 1, 1, 1, 1, 0, 1, 1, 0, 1, 1, 1, 1, 1, 1, 1, 1, 0, 1, 1, 0, 1, 1, 1, 1, 1, 1],
    [ 1, 1, 1, 1, 1, 1, 0, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 0, 1, 1, 1, 1, 1, 1],
    [ 1, 1, 1, 1, 1, 1, 0, 1, 1, 0, 1, 1, 1, 1, 1, 1, 1, 1, 0, 1, 1, 0, 1, 1, 1, 1, 1, 1],
    [ 1, 1, 1, 1, 1, 1, 0, 1, 1, 0, 1, 1, 1, 1, 1, 1, 1, 1, 0, 1, 1, 0, 1, 1, 1, 1, 1, 1],
    [ 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1],
    [ 1, 0, 1, 1, 1, 1, 0, 1, 1, 1, 1, 1, 0, 1, 1, 0, 1, 1, 1, 1, 1, 0, 1, 1, 1, 1, 0, 1],
    [ 1, 0, 1, 1, 1, 1, 0, 1, 1, 1, 1, 1, 0, 1, 1, 0, 1, 1, 1, 1, 1, 0, 1, 1, 1, 1, 0, 1],
    [ 1, 0, 0, 0, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 0, 0, 0, 1],
    [ 1, 1, 1, 0, 1, 1, 0, 1, 1, 0, 1, 1, 1, 1, 1, 1, 1, 1, 0, 1, 1, 0, 1, 1, 0, 1, 1, 1],
    [ 1, 1, 1, 0, 1, 1, 0, 1, 1, 0, 1, 1, 1, 1, 1, 1, 1, 1, 0, 1, 1, 0, 1, 1, 0, 1, 1, 1],
    [ 1, 0, 0, 0, 0, 0, 0, 1, 1, 0, 0, 0, 0, 1, 1, 0, 0, 0, 0, 1, 1, 0, 0, 0, 0, 0, 0, 1],
    [ 1, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 1, 1, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 1],
    [ 1, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 1, 1, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 1],
    [ 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1],
    [ 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1],
])

##################################################
#
################################################
import pygame
WINDOW_WIDTH = MAZE_COLS * 20  # 20 px per cell
WINDOW_HEIGHT = MAZE_ROWS * 20
CELL_SIZE = 20

# Colors
BLACK_C = (0, 0, 0)
BLUE_C = (0, 0, 255)
YELLOW_C = (255, 255, 0)
WHITE_C = (255, 255, 255)
RED_C = (255, 0, 0)
PINK_C = (255, 182, 193)
CYAN_C = (0, 255, 255)
ORANGE_C = (255, 165, 0)
FRIGHTENED_C = (0, 0, 128)  # Dark blue for frightened ghosts

# Pygame initialization
pygame.init()
screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
pygame.display.set_caption("Pacman")
clock = pygame.time.Clock()

def render_game(game_state):
    """
    Render the game using Pygame.
    :param game_state: Instance of GameState containing all game elements
    """
    # Clear the screen
    screen.fill(BLACK_C)

    # Draw walls
    for r in range(MAZE_ROWS):
        for c in range(MAZE_COLS):
            if game_state.wall_at(r, c):
                pygame.draw.rect(screen, BLUE_C, (c * CELL_SIZE, r * CELL_SIZE, CELL_SIZE, CELL_SIZE))

    # Draw pellets
    for r in range(MAZE_ROWS):
        for c in range(MAZE_COLS):
            if game_state.pelletAt(r, c):
                if ((r == 3) or (r == 23)) and ((c == 1) or (c == 26)):
                    pygame.draw.circle(screen, WHITE_C, (c * CELL_SIZE + CELL_SIZE // 2, r * CELL_SIZE + CELL_SIZE // 2), CELL_SIZE // 2 - 2)
                else:
                    pygame.draw.circle(screen, WHITE_C, (c * CELL_SIZE + CELL_SIZE // 2, r * CELL_SIZE + CELL_SIZE // 2), 3)

    # Draw Pacman
    pacman = game_state.pacmanLoc
    pygame.draw.circle(screen, YELLOW_C, (pacman.col * CELL_SIZE + CELL_SIZE // 2, pacman.row * CELL_SIZE + CELL_SIZE // 2), CELL_SIZE // 2 - 2)

    # Draw ghosts
    ghost_colors = [RED_C, PINK_C, CYAN_C, ORANGE_C]
    for i, ghost in enumerate(game_state.ghosts):
        if ghost.is_frightened():
            color = FRIGHTENED_C
        else:
            color = ghost_colors[i]
        ghost_loc = ghost.location
        pygame.draw.circle(screen, color, (ghost_loc.col * CELL_SIZE + CELL_SIZE // 2, ghost_loc.row * CELL_SIZE + CELL_SIZE // 2), CELL_SIZE // 2 - 4)

    # Draw fruit (if active)
    if game_state.fruit_exists():
        fruit_loc = game_state.fruitLoc
        pygame.draw.circle(screen, ORANGE_C, (fruit_loc.col * CELL_SIZE + CELL_SIZE // 2, fruit_loc.row * CELL_SIZE + CELL_SIZE // 2), CELL_SIZE // 2 - 2)

    font = pygame.font.Font(None, 24)
    score_text = font.render(f"Score: {game_state.currScore}", True, WHITE_C)
    screen.blit(score_text, (4, 16*17))
    lives_text = font.render(f"Lives: {game_state.currLives}", True, WHITE_C)
    screen.blit(lives_text, (4, 16*18))  
    level_text = font.render(f"Level: {game_state.currLevel}", True, WHITE_C)
    screen.blit(level_text, (4, 16*19))
    
    # Display the screen
    # pygame.time.delay(100)  # Delay for a visible frame rate
    pygame.display.flip()
    clock.tick(10)


def binary_to_numpy(binary_rows, num_cols):
    # Convert binary rows directly to a numpy array using bit manipulation
    return np.array([[int(bool(row & (1 << (num_cols - 1 - col)))) for col in range(num_cols)] for row in binary_rows], dtype=int)

###############################################################################
#                       LocationState & GhostState                            #
###############################################################################

class LocationState:
    """
    Synchronous version of the location state.
    """
    def __init__(self, row, col, dir_):
        self.row = row
        self.col = col
        self.dir = dir_

    def collides_with(self, other) -> bool:
        if self.row >= 32 or self.col >= 32:
            return False
        if other.row >= 32 or other.col >= 32:
            return False
        return (self.row == other.row) and (self.col == other.col)

    def is_empty(self) -> bool:
        return (self.row == EmptyLocation.row and
                self.col == EmptyLocation.col)

    def get_dir(self) -> int:
        return self.dir

    def get_reversed_dir(self) -> int:
        d = self.dir
        if d == Directions.UP:    return Directions.DOWN
        if d == Directions.DOWN:  return Directions.UP
        if d == Directions.LEFT:  return Directions.RIGHT
        if d == Directions.RIGHT: return Directions.LEFT
        return d

    def get_coords(self):
        return (self.row, self.col)
    
    def getCoords(self):
        return (self.row, self.col)

    def get_neighbor_coords(self, direction: int):
        return (self.row + DROW[direction],
                self.col + DCOL[direction])

    def get_ahead_coords(self, spaces: int):
        return (self.row + DROW[self.dir]*spaces,
                self.col + DCOL[self.dir]*spaces)

    def copy_from(self, other: 'LocationState'):
        self.row, self.col = other.row, other.col
        self.dir = other.dir

    def advance_from(self, other: 'LocationState'):
        r, c = other.get_ahead_coords(1)
        self.row, self.col = r, c
        self.dir = other.get_dir()

    def update_dir(self, new_dir: int):
        self.dir = new_dir

    def update_coords(self, row: int, col: int):
        self.row = row
        self.col = col
    
        
        
    #############################
    #Interface
    def distance_to(self, other):
        return abs(self.row - other.row) + abs(self.col - other.col)
    
    def distance_to_point(self, other):
        return abs(self.row - other[0]) + abs(self.col - other[1])
    
    def at(self, row: int, col: int) -> bool:
        """
        Determine whether a row and column intersect with this location
        """

        # Check the compared position is not an empty location
        if (row >= 31) or (col >= 28):
            return False

        # Return whether the rows and columns both match
        return (self.row == row) and (self.col == col)
    
    def getDirection(self):
        return self.dir
    
    
    
    ###########################

def new_location_state(row, col, dir_) -> LocationState:
    return LocationState(row, col, dir_)

def new_location_state_copy(loc: LocationState) -> LocationState:
    return LocationState(loc.row, loc.col, loc.dir)

# EmptyLocation = LocationState(32, 32, NONE)

class GhostState:
    """
    Synchronous ghost state.
    """
    def __init__(self, game: 'GameState', color: int):
        self.game = game
        self.color = color

        self.location = LocationState(EmptyLocation.row, EmptyLocation.col, EmptyLocation.dir)
        sp = ghostSpawnLocs[color]
        self.nextLoc = LocationState(sp[0], sp[1], sp[2])

        st = ghostScatterTargets[color]
        self.scatterTarget = LocationState(st[0], st[1], st[2])

        self.trappedSteps = GHOST_TRAPPED_STEPS[color]
        self.frightSteps = 0
        self.spawning = True
        self.eaten = False

        if color >= numActiveGhosts:
            self.nextLoc.update_coords(EmptyLocation.row, EmptyLocation.col)

    def set_fright_steps(self, steps: int):
        self.frightSteps = steps

    def dec_fright_steps(self):
        if self.frightSteps > 0:
            self.frightSteps -= 1

    def get_fright_steps(self) -> int:
        return self.frightSteps

    
    def is_frightened(self) -> bool:
        return (self.frightSteps > 0)

    def set_trapped_steps(self, steps: int):
        self.trappedSteps = steps

    def dec_trapped_steps(self):
        if self.trappedSteps > 0:
            self.trappedSteps -= 1

    def is_trapped(self) -> bool:
        return (self.trappedSteps > 0)

    def set_spawning(self, val: bool):
        self.spawning = val

    def is_spawning(self) -> bool:
        return self.spawning

    def set_eaten(self, val: bool):
        self.eaten = val

    def is_eaten(self) -> bool:
        return self.eaten

    def reset(self):
        if self.color >= numActiveGhosts:
            return
        self.set_spawning(True)
        self.set_trapped_steps(GHOST_TRAPPED_STEPS[self.color])
        self.set_fright_steps(0)
        self.location.update_coords(EmptyLocation.row, EmptyLocation.col)
        sp = ghostSpawnLocs[self.color]
        self.nextLoc.update_coords(sp[0], sp[1])
        self.nextLoc.update_dir(sp[2])

    def respawn(self):
        if self.color >= numActiveGhosts:
            return
        self.set_spawning(True)
        self.set_eaten(True)
        self.location.update_coords(EmptyLocation.row, EmptyLocation.col)

        if self.color == RED:
            pink_spawn = ghostSpawnLocs[PINK]
            self.nextLoc.update_coords(pink_spawn[0], pink_spawn[1])
            self.nextLoc.update_dir(Directions.UP)
        else:
            sp = ghostSpawnLocs[self.color]
            self.nextLoc.update_coords(sp[0], sp[1])
            self.nextLoc.update_dir(Directions.UP)

    def update(self):
        # If at red spawn and direction != down
        rs = ghostSpawnLocs[RED]
        tmpRedLoc = LocationState(rs[0], rs[1], rs[2])
        if (self.location.collides_with(tmpRedLoc) and
            self.location.get_dir() != Directions.DOWN):
            self.set_spawning(False)

        if self.is_eaten():
            self.set_eaten(False)
            self.set_fright_steps(0)

        if self.is_frightened():
            self.dec_fright_steps()

        self.location.copy_from(self.nextLoc)

    def plan(self):
        if self.location.is_empty():
            return
        self.nextLoc.advance_from(self.location)

        if self.is_trapped():
            rd = self.nextLoc.get_reversed_dir()
            self.nextLoc.update_dir(rd)
            self.dec_trapped_steps()
            return

        fsteps = self.get_fright_steps()
        sp = self.is_spawning()
        mode = self.game.get_last_unpaused_mode()

        # pick target
        # If spawning and not inside red's location
        rs = ghostSpawnLocs[RED]
        tmpRedLoc = LocationState(rs[0], rs[1], rs[2])
        if sp and (not self.location.collides_with(tmpRedLoc)) and (not self.nextLoc.collides_with(tmpRedLoc)):
            target_r, target_c = rs[0], rs[1]
        elif mode == CHASE:
            target_r, target_c = self.game.get_chase_target(self.color)
        elif mode == SCATTER:
            st = self.scatterTarget.get_coords()
            target_r, target_c = st[0], st[1]
        else:
            # paused => do nothing special, keep going
            return

        num_valid = 0
        valid_dir = [False]*4
        dist_sq = [999999]*4

        for d in range(4):
            nr, nc = self.nextLoc.get_neighbor_coords(d)
            if not self.game.wall_at(nr, nc):
                # if spawning, ghost can pass ghost house, etc.
                if sp and self.game.ghost_spawn_at(nr, nc):
                    pass
                if sp and nr == GHOST_HOUSE_EXIT_ROW and nc == GHOST_HOUSE_EXIT_COL:
                    pass
                if d == self.nextLoc.get_reversed_dir():
                    continue
                valid_dir[d] = True
                dist_sq[d] = self.game.dist_sq(nr, nc, target_r, target_c)
                num_valid += 1

        if num_valid == 0:
            print("stucked ghost")
            return

        if fsteps > 1:
            # random
            idx = self.game.rng.randint(0, num_valid-1)
            count = 0
            for d in range(4):
                if valid_dir[d]:
                    if count == idx:
                        self.nextLoc.update_dir(d)
                        return
                    count += 1
            return

        best_dir = Directions.UP
        best_dist = 999999
        for d in range(4):
            if valid_dir[d] and dist_sq[d] < best_dist:
                best_dir = d
                best_dist = dist_sq[d]

        self.nextLoc.update_dir(best_dir)
        
    def isFrightened(self) -> bool:
        return (self.frightSteps > 0)
    
    def guessPlan(self, state) -> None:
        """
        Use incomplete knowledge of the current game state to predict where the
        ghosts might aim at the next step
        """

        # For the same reason as in move(), ignore spawning ghosts during short-
        # term projections into the future
        if self.spawning:
            return

        # If the ghost is at an empty location, ignore it
        if self.location.row >= 32 or self.location.col >= 32:
            return

        # Row and column at the next step
        nextRow: int = self.location.row + DROW[self.location.dir]
        nextCol: int = self.location.col + DCOL[self.location.dir]

        # Pacman row and column
        pacmanRow: int = state.pacmanLoc.row
        pacmanCol: int = state.pacmanLoc.col
        pacmanRowDir: int = DROW[state.pacmanLoc.dir]
        pacmanColDir: int = DCOL[state.pacmanLoc.dir]

        # Red ghost's location
        redRow: int = state.ghosts[RED].location.row
        redCol: int = state.ghosts[RED].location.col

        # Target row and column
        targetRow: int = 0
        targetCol: int = 0

        # Choose a target for the ghost based on its color
        if state.mode == CHASE:
            # Red targets Pacman
            if self.color == RED:
                targetRow = pacmanRow
                targetCol = pacmanCol

            # Pink targets the space 4 ahead of Pacman
            elif self.color == PINK:
                targetRow = pacmanRow + 4 * pacmanRowDir
                targetRow = pacmanCol + 4 * pacmanColDir

            # Cyan targets the position of red, reflected about the position 2 spaces
            # ahead of Pacman
            elif self.color == CYAN:
                targetRow = 2 * pacmanRow + 4 * pacmanRowDir - redRow
                targetCol = 2 * pacmanCol + 4 * pacmanColDir - redCol

            # Orange targets Pacman, but only if Pacman is farther than 8 spaces away
            elif self.color == ORANGE:
                distSqToPacman = (nextRow - pacmanRow) * (nextRow - pacmanRow) + (
                    nextCol - pacmanCol
                ) * (nextCol - pacmanCol)
                targetRow = (
                    pacmanRow
                    if (distSqToPacman < 64)
                    else ghostScatterTargets[ORANGE][0]
                )
                targetCol = (
                    pacmanCol
                    if (distSqToPacman < 64)
                    else ghostScatterTargets[ORANGE][1]
                )

        # In scatter mode, each ghost tracks a fixed target at a corner of the maze
        if state.mode == SCATTER:
            targetRow = ghostScatterTargets[self.color][0]
            targetCol = ghostScatterTargets[self.color][1]

        # Calculate the distance squared to the target, for all 4 moves
        minDist = 0xFFFFFFF
        maxDist = -1
        minDir = Directions.UP
        maxDir = Directions.UP
        for direction in [Directions.UP, Directions.DOWN, Directions.LEFT, Directions.RIGHT]:
            if direction != Directions.NONE:
                # Avoid reversals, as ghosts are not typically allowed to reverse
                if (
                    DROW[direction] + DROW[self.location.dir] != 0
                    or DCOL[direction] + DCOL[self.location.dir] != 0
                ):
                    # Check whether this new location would be valid (not in a wall)
                    newRow = nextRow + DROW[direction]
                    newCol = nextCol + DCOL[direction]
                    if not state.wallAt(newRow, newCol):
                        # Compare the distance squared to the target to the current best;
                        # if it is better, choose it to be the new ghost plan
                        distSqToTarget = (newRow - targetRow) * (newRow - targetRow) + (
                            newCol - targetCol
                        ) * (newCol - targetCol)
                        if distSqToTarget < minDist:
                            minDir = direction
                            minDist = distSqToTarget
                        elif distSqToTarget >= maxDist:
                            maxDir = direction
                            maxDist = distSqToTarget

        # Update the best direction to be the plan
        self.plannedDirection = minDir if (not self.isFrightened()) else maxDir

        return minDir if (not self.isFrightened()) else maxDir

###############################################################################
#                           GameState (Synchronous)                           #
###############################################################################

class GameState:
    """
    A synchronous version of the previously concurrency-based GameState.
    We do everything in .step() or in single-thread style.
    """
    def __init__(self):
        self.currTicks = 0
        self.updatePeriod = INIT_UPDATE_PERIOD
        self.mode = PAUSED
        self.lastUnpausedMode = INIT_MODE
        self.pauseOnUpdate = False
        self.modeSteps = MODE_DURATIONS[INIT_MODE]
        self.levelSteps = LEVEL_DURATION

        self.currScore = 0
        self.currLevel = INIT_LEVEL
        self.currLives = INIT_LIVES

        self.pacmanLoc = LocationState(pacmanSpawnLoc[0], pacmanSpawnLoc[1], pacmanSpawnLoc[2])
        self.fruitLoc  = LocationState(fruitSpawnLoc[0], fruitSpawnLoc[1], fruitSpawnLoc[2])
        self.fruitSteps = 0

        self.ghosts = [GhostState(self, c) for c in range(NUM_COLORS)]
        self.ghostCombo = 0


        self.pellets = initPellets.copy()
        self.num_pellets = INIT_PELLET_COUNT

        self.walls = initWalls.copy()

        # RNG for ghosts
        self.rng = random.Random(time.time())
        
        self.reward = 0

    # Ticks
    def get_curr_ticks(self):
        return self.currTicks

    def next_tick(self):
        # no concurrency, just increment
        if self.currTicks == 0xffff:
            return
        elif self.currTicks == 0xfffe:
            self.pause()
            # you can print a log if you want
        self.currTicks += 1

    # Mode
    def get_mode(self):
        return self.mode

    def set_mode(self, m):
        self.mode = m

    def get_last_unpaused_mode(self):
        if self.mode != PAUSED:
            return self.mode
        return self.lastUnpausedMode

    def set_last_unpaused_mode(self, m):
        self.lastUnpausedMode = m

    def is_paused(self):
        return (self.mode == PAUSED)

    def pause(self):
        if self.is_paused():
            return
        self.set_last_unpaused_mode(self.get_mode())
        self.set_mode(PAUSED)

    def play(self):
        if not self.is_paused():
            return
        if self.currLives == 0 or self.currTicks == 0xffff:
            return
        self.set_mode(self.get_last_unpaused_mode())

    def get_pause_on_update(self):
        return self.pauseOnUpdate

    def set_pause_on_update(self, val):
        self.pauseOnUpdate = val

    # levels
    def get_level(self):
        return self.currLevel
    
    def set_level(self, val):
        self.currLevel = val
        suggestedPeriod = int(INIT_UPDATE_PERIOD) - 2*(int(val) - 1)
        self.updatePeriod = max(1, suggestedPeriod)
        
    def increment_level(self):
        level = self.get_level()
        
        if(level == 255):
            return

        self.currLevel += 1
        suggestedPeriod = int(INIT_UPDATE_PERIOD) - 2*(int(level))
        self.updatePeriod = max(1, suggestedPeriod)
            
    # Steps
    def get_mode_steps(self):
        return self.modeSteps

    def set_mode_steps(self, s):
        self.modeSteps = s

    def decrement_mode_steps(self):
        if self.modeSteps > 0:
            self.modeSteps -= 1

    def get_level_steps(self):
        return self.levelSteps

    def set_level_steps(self, s):
        self.levelSteps = s

    def decrement_level_steps(self):
        if self.levelSteps > 0:
            self.levelSteps -= 1

    def handle_step_events(self):
        ms = self.get_mode_steps()
        ls = self.get_level_steps()

        if ms == 0:
            current_mode = self.get_mode()
            if current_mode == CHASE:
                self.set_mode(SCATTER)
                self.set_mode_steps(MODE_DURATIONS[SCATTER])
            elif current_mode == SCATTER:
                self.set_mode(CHASE)
                self.set_mode_steps(MODE_DURATIONS[CHASE])
            elif current_mode == PAUSED:
                lum = self.get_last_unpaused_mode()
                if lum == CHASE:
                    self.set_last_unpaused_mode(SCATTER)
                    self.set_mode_steps(MODE_DURATIONS[SCATTER])
                elif lum == SCATTER:
                    self.set_last_unpaused_mode(CHASE)
                    self.set_mode_steps(MODE_DURATIONS[CHASE])

            self.reverse_all_ghosts()

        if ls == 0:
            # apply penalty
            new_up = max_(1, self.updatePeriod - 2)
            self.updatePeriod = new_up
            self.set_level_steps(LEVEL_PENALTY_DURATION)

        if self.num_pellets >= ANGER_THRESHOLD1:
            self.decrement_mode_steps()

        self.decrement_level_steps()
        self.decrement_fruit_steps()

    # Score, Lives
    def get_score(self):
        return self.currScore

    def increment_score(self, val):
        sc = self.currScore
        sc = min_(sc + val, 65535)
        self.currScore = sc

    def get_lives(self):
        return self.currLives

    def set_lives(self, l):
        self.currLives = l

    def decrement_lives(self):
        l = self.currLives
        if l == 3:
            self.write_score(1)
        if l == 2:
            self.write_score(2)
        if l == 1:
            self.write_score(3)
            # mimic the original exit
            sys.exit(0) 
        if l == 0:
            return
        self.currLives -= 1

    def write_score(self, iteration: int):
        # writes to outputX.txt
        dir_ = os.getcwd()
        if iteration == 1:
            fpath = os.path.join(dir_, "output1.txt")
        elif iteration == 2:
            fpath = os.path.join(dir_, "output2.txt")
        else:
            fpath = os.path.join(dir_, "output3.txt")

        try:
            with open(fpath, "a") as f:
                sc = self.get_score()
                now_str = datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")
                f.write(f"{now_str}\n{sc}\n----\n")
        except:
            pass

    # Pellets
    def get_num_pellets(self):
        return self.num_pellets

    def decrement_num_pellets(self):
        if self.num_pellets > 0:
            self.num_pellets -= 1

    def reset_pellets(self):
        self.pellets = initPellets.copy()
        self.num_pellets = INIT_PELLET_COUNT

    # Fruit
    def get_fruit_steps(self):
        return self.fruitSteps

    def set_fruit_steps(self, s):
        self.fruitSteps = s

    def decrement_fruit_steps(self):
        if self.fruitSteps > 0:
            self.fruitSteps -= 1

    def fruit_exists(self):
        return (self.fruitSteps > 0)

    # Maze
    def pelletAt(self, row: int, col: int) -> bool:
        """
        Helper function to check if a pellet is at a given location
        """
        return self.pellets[row, col]
    
    def wall_at(self, row, col):
        if row < 0 or row >= MAZE_ROWS or col < 0 or col >= MAZE_COLS:
            return True
        return self.walls[row, col] 
    
    def wallAt(self, row, col):
        if row < 0 or row >= MAZE_ROWS or col < 0 or col >= MAZE_COLS:
            return True
        return self.walls[row, col]

    def ghost_spawn_at(self, row, col):
        return row >= 11 and row <= 14 and col >= 11 and col <= 15

    def dist_sq(self, r1, c1, r2, c2):
        return (r1 - r2)**2 + (c1 - c2)**2

    def get_chase_target(self, color: int):
        prow, pcol = self.pacmanLoc.row, self.pacmanLoc.col
        if color == RED:
            return (prow, pcol)
        elif color == PINK:
            ar, ac = self.pacmanLoc.get_ahead_coords(4)
            return (ar, ac)
        elif color == CYAN:
            ar, ac = self.pacmanLoc.get_ahead_coords(2)
            #Get the current location of the red ghost
            redRow, redCol = self.ghosts[RED].location.getCoords()
            return ((2*ar - redRow), (2*ac - redCol))
        elif color == ORANGE:
            rg = self.ghosts[RED].location
            dist = self.dist_sq(prow, pcol, rg.row, rg.col)
            if dist < 64:
                # scatter corner
                st = ghostScatterTargets[ORANGE]
                return (st[0], st[1])
            else:
                return (prow, pcol)
        return (EmptyLocation.row, EmptyLocation.col)
    
    
    
    ##################collisions######################
    
    def check_collisions(self):
        """
        Check for collisions between Pacman and ghosts, and handle them appropriately.
        """
        # List of ghosts that need to respawn
        ghosts_to_respawn = []

        # Loop over all the ghosts
        for ghost in self.ghosts:
            # Check each collision individually
            if self.pacmanLoc.collides_with(ghost.location):
                # If the ghost was already eaten, skip it
                if ghost.is_eaten():
                    continue

                # If the ghost is frightened, Pacman eats it; otherwise, Pacman dies
                if ghost.is_frightened():
                    ghosts_to_respawn.append(ghost)  # Add the ghost to the respawn list
                else:
                    self.death_reset()
                    return

        # If no ghosts need to respawn, there's no more work to do
        if not ghosts_to_respawn:
            return

        # Handle ghost respawns
        self.respawn_ghosts(ghosts_to_respawn)
    
    ################### Reset #######################
    def death_reset(self):
        """
        Reset the board (while leaving pellets alone) after Pacman dies.
        """
        # Set the game to be paused at the next update
        # self.set_pause_on_update(True)

        # Set Pacman to be in an empty state
        self.pacmanLoc.row = EmptyLocation.row
        self.pacmanLoc.col = EmptyLocation.col
        self.pacmanLoc.dir = EmptyLocation.dir

        # Decrease the number of lives Pacman has left
        self.decrement_lives()

        # If the mode is not the initial mode and the ghosts aren't angry,
        # change the mode back to the initial mode
        if self.get_num_pellets() > ANGER_THRESHOLD1:
            self.set_mode(INIT_MODE)
            self.set_mode_steps(MODE_DURATIONS[INIT_MODE])

        # Set the fruit steps back to 0
        self.set_fruit_steps(0)

        # Reset all the ghosts to their original locations
        self.reset_all_ghosts()


    def level_reset(self):
        """
        Reset the board (including pellets) after Pacman clears a level.
        """
        # Set the game to be paused at the next update
        # self.set_pause_on_update(True)

        # Set Pacman to be in an empty state
        self.pacmanLoc.row = EmptyLocation.row
        self.pacmanLoc.col = EmptyLocation.col
        self.pacmanLoc.dir = EmptyLocation.dir

        # If the mode is not the initial mode, change it
        self.set_mode(INIT_MODE)
        self.set_mode_steps(MODE_DURATIONS[INIT_MODE])

        # Reset the level penalty
        self.set_level_steps(LEVEL_DURATION)

        # Set the fruit steps back to 0
        self.set_fruit_steps(0)

        # Reset all the ghosts to their original locations
        self.reset_all_ghosts()

        # Reset the pellet array and count
        self.reset_pellets()

    # Ghost updates
    ##!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
    def reverse_all_ghosts(self):
        for g in self.ghosts:
            rd = g.location.get_reversed_dir()
            g.location.update_dir(rd)
            rd2 = g.nextLoc.get_reversed_dir()
            g.nextLoc.update_dir(rd2)

    # Pacman
    def try_respawn_pacman(self):
        if self.pacmanLoc.is_empty() and (self.currLives > 0):
            self.pacmanLoc.update_coords(pacmanSpawnLoc[0], pacmanSpawnLoc[1])
            self.pacmanLoc.update_dir(pacmanSpawnLoc[2])

    # High-level steps
    def update_all_ghosts(self):
        for g in self.ghosts:
            g.update()

    def plan_all_ghosts(self):
        for g in self.ghosts:
            g.plan()

######################################### Ghost Movement ####################################
    
    def frighten_all_ghosts(self):
        """
        Frighten all ghosts at once by setting their fright steps
        and trapping them briefly to reverse direction.
        """
        # Reset the ghost respawn combo back to 0
        self.ghostCombo = 0

        # Loop over all the ghosts
        for ghost in self.ghosts:
            # Set the fright steps to a specified value
            ghost.set_fright_steps(GHOST_FRIGHT_STEPS)
            
            # Trap the ghost for one step if it's not already trapped
            if not ghost.is_trapped():
                ghost.set_trapped_steps(1)
    
    def reverse_all_ghosts(self):
        """
        Reverse the direction of all ghosts by trapping them briefly.
        """
        # Loop over all the ghosts
        for ghost in self.ghosts:
            # Trap the ghost for one step if it's not already trapped
            if not ghost.is_trapped():
                ghost.set_trapped_steps(1)

    def reset_all_ghosts(self):
        """
        Reset all ghosts to their initial state and handle game-over behavior.
        """
        # Reset the ghost respawn combo back to 0
        self.ghostCombo = 0

        # Reset each of the ghosts
        for ghost in self.ghosts:
            ghost.reset()

        # If no lives are left, make the ghosts "stare menacingly" at the player
        if self.get_lives() == 0:
            for ghost in self.ghosts:
                if ghost.color != ORANGE:
                    ghost.nextLoc.update_dir(Directions.NONE)
                else:  # Orange ghost avoids eye contact
                    ghost.nextLoc.update_dir(Directions.LEFT)

    
    def respawn_ghosts(self, ghosts_to_respawn):
        """
        Respawn ghosts from the provided list.
        :param ghosts_to_respawn: List of ghosts that need to respawn
        """
        # Loop over the ghosts that need to respawn
        for ghost in ghosts_to_respawn:
            # Respawn the ghost
            ghost.respawn()

            # Add points corresponding to the current combo length
            self.increment_score(COMBO_MULTIPLIER * (2 ** self.ghostCombo))
            self.reward += COMBO_MULTIPLIER * (2 ** self.ghostCombo)

            # Increment the ghost respawn combo
            self.ghostCombo += 1
                
    def update_ready(self) -> bool:
        # In the old code, "if !paused then update"
        
        return (not self.is_paused()) and (self.get_curr_ticks())%self.updatePeriod
    
    
    
    ######################### Interface function
    def numPellets(self):
        return self.num_pellets
    
    def fruitAt(self, row: int, col: int) -> bool:
        return (
            (self.fruitSteps > 0)
            and (row == self.fruitLoc.row)
            and (col == self.fruitLoc.col)
        )
    
    

###############################################################################
#                           Gym Environment                                   #
###############################################################################

class PacmanEnv(gym.Env):
    """
    A synchronous Pacman environment. 
    Action space: 0=up,1=left,2=down,3=right,4=none
    """
    metadata = {"render.modes": ["human"]}

    def __init__(self):
        super(PacmanEnv, self).__init__()

        # 5 discrete actions
        self.action_space = spaces.Discrete(5)
        
        self.observation_space = spaces.Dict({
            "pellets": spaces.Box(low=0, high=1, shape=(31, 27), dtype=np.int8),  # 31x27 grid with 0s and 1s
            "lives": spaces.Discrete(4),  # Lives: 0, 1, 2, or 3
            "pacman_location": spaces.Box(low=0, high=31, shape=(2,), dtype=np.int32),  # (row, col)
            "pacman_direction": spaces.Discrete(4),  # 0: up, 1: left, 2: down, 3: right
            "score": spaces.Box(low=0, high=np.inf, shape=(), dtype=np.int32),  # Integer score
            "game_mode": spaces.Discrete(3),  # 0 = paused, 1 = scatter, 2 = chase
            "ghosts": spaces.Dict({  # 4 ghosts with location, direction, and frightened status
                "red": spaces.Dict({
                    "location": spaces.Box(low=0, high=31, shape=(2,), dtype=np.int32),  # (row, col)
                    "direction": spaces.Discrete(4),
                    "frightened": spaces.Discrete(2)  # 0 = normal, 1 = frightened
                }),
                "blue": spaces.Dict({
                    "location": spaces.Box(low=0, high=31, shape=(2,), dtype=np.int32),
                    "direction": spaces.Discrete(4),
                    "frightened": spaces.Discrete(2)
                }),
                "pink": spaces.Dict({
                    "location": spaces.Box(low=0, high=31, shape=(2,), dtype=np.int32),
                    "direction": spaces.Discrete(4),
                    "frightened": spaces.Discrete(2)
                }),
                "orange": spaces.Dict({
                    "location": spaces.Box(low=0, high=31, shape=(2,), dtype=np.int32),
                    "direction": spaces.Discrete(4),
                    "frightened": spaces.Discrete(2)
                }),
            })
        })

        self.game_state = None
        self._max_steps = 0xffff #10000  # some large number
        self._episode_steps = 0
        self.reward = 0

    def reset(self):
        """
        Resets the environment to an initial state and returns an initial observation.
        """
        self.game_state = GameState()
        # We might want to "play" so that the mode is not paused, or we can keep it paused 
        # until the agent calls an action "play" or something. For simplicity:
        self.game_state.play()
        self._episode_steps = 0
        self.reward = 0
        return self._get_obs(), {}

    def step(self, action):
        """
        Execute one time-step within the environment.
        Return: (obs, reward, done, info)
        """
        self._episode_steps += 1
        self.game_state.reward = 0

        #Update game
        if self.game_state.update_ready():
            self.game_state.update_all_ghosts()
            self.game_state.try_respawn_pacman()
            if self.game_state.get_pause_on_update():
                self.game_state.pause()
                self.game_state.set_pause_on_update(False)
            self.game_state.check_collisions()
            self.game_state.handle_step_events()
            self.game_state.plan_all_ghosts()

        
        # do action
        if not self.game_state.is_paused() and not self.game_state.get_pause_on_update():
            old_r, old_c = self.game_state.pacmanLoc.row, self.game_state.pacmanLoc.col
            if action in [Directions.UP, Directions.LEFT, Directions.DOWN, Directions.RIGHT]:
                self.game_state.pacmanLoc.update_dir(action)
                new_r, new_c = self.game_state.pacmanLoc.get_ahead_coords(1)

            # Check wall
                if not self.game_state.wall_at(new_r, new_c):
                    self.game_state.pacmanLoc.update_coords(new_r, new_c)
                    # Possibly pick up pellets
                    self._pick_pellets(new_r, new_c)
                
            self.game_state.check_collisions()

        # 4) Ticks
        if not self.game_state.is_paused():
            self.game_state.next_tick()

        # 5) Calculate reward
        #    implement
        reward = self.game_state.reward

        # done if out of lives or if we exceed max steps
        done = (self.game_state.get_lives() == 0 or self._episode_steps >= self._max_steps)

        # info is optional debug data
        info = {}
        terminate = False
        obs = self._get_obs()
        return obs, reward, done, terminate, info

    def render(self, mode="human"):
        """
        
        """
        if mode == "human":
            p = self.game_state.pacmanLoc
            print(f"Pacman at (r={p.row}, c={p.col}), Score={self.game_state.get_score()}, Lives={self.game_state.get_lives()}, Ticks={self.game_state.get_curr_ticks()}")

    def close(self):
        pass

    def _get_obs(self):
        """
        Build an observation dict that matches our observation_space.
        """
        gs = self.game_state

        # Pacman's state
        pacman_location = np.array([gs.pacmanLoc.row, gs.pacmanLoc.col], dtype=np.int32)
        pacman_direction = np.int32(gs.pacmanLoc.dir)

        # Ghosts' states
        ghosts = {
            "red": {
                "location": np.array([gs.ghosts[RED].location.row, gs.ghosts[RED].location.col], dtype=np.int32),
                "direction": np.int32(gs.ghosts[RED].location.dir),
                "frightened": np.int32(gs.ghosts[RED].is_frightened())  # 1 if frightened, 0 otherwise
            },
            "blue": {
                "location": np.array([gs.ghosts[CYAN].location.row, gs.ghosts[CYAN].location.col], dtype=np.int32),
                "direction": np.int32(gs.ghosts[CYAN].location.dir),
                "frightened": np.int32(gs.ghosts[CYAN].is_frightened())
            },
            "pink": {
                "location": np.array([gs.ghosts[PINK].location.row, gs.ghosts[PINK].location.col], dtype=np.int32),
                "direction": np.int32(gs.ghosts[PINK].location.dir),
                "frightened": np.int32(gs.ghosts[PINK].is_frightened())
            },
            "orange": {
                "location": np.array([gs.ghosts[ORANGE].location.row, gs.ghosts[ORANGE].location.col], dtype=np.int32),
                "direction": np.int32(gs.ghosts[ORANGE].location.dir),
                "frightened": np.int32(gs.ghosts[ORANGE].is_frightened())
            }
        }

        # Score and lives
        score = np.int32(gs.get_score())
        lives = np.int32(gs.get_lives())

        # Pellets: Convert from numpy array to match gym spaces
        pellets = gs.pellets.copy().astype(np.int8)

        # Separate game mode observation
        game_mode = np.int32(gs.get_mode())

        return {
            "pellets": pellets,
            "lives": lives,
            "pacman_location": pacman_location,
            "pacman_direction": pacman_direction,
            "score": score,
            "ghosts": ghosts,
            "game_mode": game_mode  # Separate from ghost states
        }

    def _pick_pellets(self, row, col):
        """
        If there's a pellet at (row,col), remove it and increment score.
        """
        if row < 0 or row >= MAZE_ROWS or col < 0 or col >= MAZE_COLS:
            return
        
        if self.game_state.fruit_exists() and self.game_state.pacmanLoc.collides_with(self.game_state.fruitLoc):
            self.game_state.set_fruit_steps(0)
            self.game_state.increment_score(FRUIT_POINTS)
            self.game_state.reward += FRUIT_POINTS
        
        if (self.game_state.pellets[row, col] == 0):
            return
        
        # There's a pellet
        self.game_state.pellets[row, col] = 0 
        self.game_state.decrement_num_pellets()
        superPellet = ((row == 3) or (row == 23)) and ((col == 1) or (col == 26))
        if superPellet:
            self.game_state.frighten_all_ghosts()
            self.game_state.increment_score(SUPER_PELLET_POINTS) 
            self.game_state.reward += SUPER_PELLET_POINTS
        else:
            self.game_state.increment_score(PELLET_POINTS)
            self.game_state.reward += PELLET_POINTS
            
        numPellets = self.game_state.get_num_pellets()
        
        if ((numPellets == FRUIT_THRESHOLD1) or (numPellets == FRUIT_THRESHOLD2)) and not self.game_state.fruit_exists():
            self.game_state.set_fruit_steps(FRUIT_DURATION)

        if numPellets == ANGER_THRESHOLD1:
            new_up = max_(1, self.game_state.updatePeriod - 2)
            self.game_state.updatePeriod = new_up
            self.game_state.set_mode(CHASE)
            self.game_state.set_mode_steps(MODE_DURATIONS[CHASE])
            
            self.game_state.set_level_steps(LEVEL_PENALTY_DURATION)
        elif numPellets == ANGER_THRESHOLD2:
            new_up = max_(1, self.game_state.updatePeriod - 2)
            self.game_state.updatePeriod = new_up
            self.game_state.set_mode(CHASE)
            self.game_state.set_mode_steps(MODE_DURATIONS[CHASE])
            
        elif numPellets == 0:
            self.game_state.level_reset()
            self.game_state.increment_level()

		# gs.levelReset()
		# gs.incrementLevel()
  
################################
#DecisionModule
###################################

SUPER_PELLET_POSITIONS: list[tuple[int, int]] = [(3, 1), (3, 26), (23, 1), (23, 26)]

DISTANCE_THRESHOLD = 5
AVAILABLE = 1
UNAVAILABLE = 0
EATEN = -1

FRUIT_ROW = 17
FRUIT_COL = 13

class TargetSelector:
    def __init__(self, state):
        """
        Construct a new decision module object
        """
        self.state = state
        self.location = None
        self.super_pellets = SUPER_PELLET_POSITIONS[:]

    def decide_target_location(self):
        """
        Decide the target location for the pacman
        """
        try:
            num_pellets = self.state.numPellets()
            # if fruit is not available, for first stage sweep pellets
            if num_pellets > 210 or num_pellets < 25:
                return None
            # if fruit is available: go for it - add is_fruit_av? -> if distance to it is less than fright steps.
            elif (
                self.isFruitAvailable() is True
                and self.state.pacmanLoc.distance_to(self.state.fruitLoc)
                <= self.state.fruitSteps
            ):
                return self.state.fruitLoc
            # any other scenario, deal normally as you would.
            else:
                # check if there is a frightened ghost.
                try:
                    frightened_ghosts = self.get_frightened_ghosts()
                    closest_ghost = self.get_closest_ghost(frightened_ghosts)
                    # print("Closest ghost:", closest_ghost.color)
                    if (
                        self.state.pacmanLoc.distance_to(closest_ghost.location)
                        > closest_ghost.frightSteps * 0.8
                    ):
                        return None
                    return closest_ghost.location
                except ValueError as v:
                    print(f"Error in finding closest ghost: {v}")
                    if self.state.mode == CHASE:
                        normal_ghosts = self.get_normal_ghosts()
                        closest_ghost = self.get_closest_ghost(normal_ghosts)
                        if closest_ghost.location.distance_to(self.state.pacmanLoc) < 6:
                            return self.get_closest_super_pellet()
                    elif self.state.mode == SCATTER:
                        return None
                except Exception as e:
                    print(f"Except-all: {e}")
                    return None

        except Exception as e:
            print(f"Error in deciding target location: {e}")
            return None

    def get_frightened_ghosts(self):
        """
        Get the frightened ghosts in the game
        """
        return filter(lambda g: g.is_frightened(), self.state.ghosts)

    def get_normal_ghosts(self):
        """
        Get the normal ghosts in the game
        """
        return filter(lambda g: not g.is_frightened(), self.state.ghosts)

    def isFruitAvailable(self) -> bool:
        """
        Check if the fruit is available in the game
        """

        return self.state.fruitAt(FRUIT_ROW, FRUIT_COL)

    def get_available_super_pellets(self):
        """
        Get the available super pellets in the game
        """
        return filter(
            lambda sp: self.state.pelletAt(sp[0], sp[1]), self.super_pellets
        )

    def get_closest_super_pellet(self):
        """
        Get the closest super pellet to the current location of Pacman
        """
        try:

            available_super_pellets = self.get_available_super_pellets()

            closest_super_pellet = min(
                available_super_pellets,
                key=lambda point: self.state.pacmanLoc.distance_to_point(point),
            )

            return closest_super_pellet

        except Exception as e:
            print(f"Error in _find_closest_super_pellet: {e}")
            return None

    def get_closest_ghost(self, ghosts):
        """
        Get the closest frightened ghost to the current location of Pacman
        """
        return min(
            ghosts, key=lambda ghost: self.state.pacmanLoc.distance_to(ghost.location)
        )
        
NUM_CLUSTERS = 4
CLUSTER_STARTING_COORDINATES = [[7, 8], [7, 20], [20, 8], [20, 20]]

GRID_WIDTH = 27
GRID_HEIGHT = 31


class Cluster:
    def __init__(self, x: int, y: int, n: int) -> None:
        self.location = (x, y)
        self.num_clusters = n
        self.magnitude = 0
        self.x_swings, self.y_swings = int(GRID_WIDTH / self.num_clusters), int(
            GRID_HEIGHT / self.num_clusters
        )
        self.x_swings += 1
        self.y_swings -= 1

    def update_magnitude(self, gs: GameState):
        self.magnitude = 0
        for i in range(
            self.location[0] - self.x_swings,
            self.location[0] + self.x_swings,
        ):
            for j in range(
                self.location[1] - self.y_swings,
                self.location[1] + self.y_swings,
            ):
                if gs.pelletAt(i, j):
                    if (x := gs.pacmanLoc.distance_to_point(self.location)) != 0:
                        self.magnitude += 100 / (x**2)
                    else:
                        self.magnitude += 100
                        
class Heuristic:
    def __init__(self, state: GameState):
        self.state = state
        self.heuristics = [
            self._manhattan_distance,
            self._avoid_too_close_to_normal_ghosts,
            self._prefer_close_to_scared_ghosts,
            self._cluster_heuristic,
        ]
        self.num_heuristics = len(self.heuristics)

        self._clusters = [
            Cluster(coords[0], coords[1], 4) for coords in CLUSTER_STARTING_COORDINATES
        ]

    def _manhattan_distance(self):
        return distance(self.curr, self.target)

    def _avoid_too_close_to_normal_ghosts(self):
        """
        Avoid being too close to normal ghosts
        """

        normal_ghosts = filter(lambda g: not g.isFrightened(), self.state.ghosts)
        penalties = map(
            lambda g: DISTANCE_THRESHOLD
            - min(DISTANCE_THRESHOLD, g.location.distance_to_point(self.curr)),
            normal_ghosts,
        )

        return sum(penalties)

    def _prefer_close_to_scared_ghosts(self):
        """
        Prefers being close to scared ghosts
        """

        scared_ghosts = filter(
            lambda g: g.isFrightened() and not g.spawning, self.state.ghosts
        )
        bonuses = map(
            lambda g: min(DISTANCE_THRESHOLD, g.location.distance_to_point(self.curr))
            - DISTANCE_THRESHOLD,
            scared_ghosts,
        )

        return sum(bonuses)

    def _cluster_heuristic(self, curr):
        # Bring all clusters up to date wrt current pacman location
        for cluster in self._clusters:
            cluster.update_magnitude(self.state)

        # idea: select what cluster region the pellet belongs to, then return the magnitude of that cluster.
        # This is used as a 'discount' of the distance, to incentivise staying in cluster region
        try:
            x_s, y_s = self._clusters[0].x_swings, self._clusters[0].y_swings
        except Exception as e:
            print(f"Error in swings: {e}")
            print(curr)
            return 0

        n_x, n_y = curr[0], curr[1]

        cluster_num = -1

        for i in range(len(self._clusters)):
            # idea: start in cluster region 1. If both elements of diffs negative, pellet in cluster region. If not check another region, until found
            c_x, c_y = (
                self._clusters[i].location[0] + x_s,
                self._clusters[i].location[1] + y_s,
            )
            diffs = n_x - c_x, n_y - c_y
            if diffs[0] < 0 and diffs[1] < 0:
                cluster_num = i
                break

        if cluster_num == -1:
            # something went wrong, dont apply heuristic
            return 0
        return self._clusters[cluster_num].magnitude

    def get_overall_heuristic(self, curr, target):
        self.curr = curr
        self.target = target

        best_heuristic_score = float("-inf")  # Initialize with negative infinity

        for h in self.heuristics:
            heuristic_score = 0

            if h == self._cluster_heuristic:
                curr_int = [curr[0], curr[1]]
                heuristic_score = h(curr_int)

            elif h in [
                self._avoid_too_close_to_normal_ghosts,
                self._prefer_close_to_scared_ghosts,
            ]:
                heuristic_score = h() * 1000  # Experiment with weights

            else:
                heuristic_score = h()

            heuristic_score /= self.num_heuristics
            best_heuristic_score = max(best_heuristic_score, heuristic_score)

        return best_heuristic_score

import heapq


class DecisionModule:
    def __init__(self, state) -> None:
        """
        Construct a new decision module object
        """
        self.left_count = 5
        self.right_count = 5
        # Game state object to store the game information
        self.state = state
        self.heuristic = Heuristic(state)
        self.target = TargetSelector(state)
        self.previous_location = self.state.pacmanLoc
        self.same_move_counter = 0

    def _get_target(self):
        try:
            self.target.location = self.target.decide_target_location()
            if isinstance(self.target.location, tuple):
                self.target.location = LocationState(self.target.location[0], self.target.location[1], Directions.NONE)
            # if None - go for the closest pellet.
            if self.target.location is None or not self._is_pellet_safe(
                (self.target.location.row, self.target.location.col)
            ):

                self.target.location = self._find_closest_safe_pellet()

            return self.target.location

        except Exception as e:
            print(f"cant get target: {e}")
            return self._get_away_from_ghosts_when_cant_find_pellets()

    def _is_pellet_safe(self, pellet) -> bool:
        normal_ghosts = [g for g in self.state.ghosts if not g.isFrightened()]
        return all(
            g.location.distance_to_point(pellet) > DISTANCE_THRESHOLD for g in normal_ghosts
        )

    def are_pellets_in_core(self) -> bool:
        return any(
            self.state.pelletAt(x, y) for x in range(5, 23) for y in range(5, 23)
        )

    def _find_closest_safe_pellet(self):
        """
        Find the closest pellet to the current location of Pacman
        It skips any pellets that are within a CONSTANT distance of any normal ghost

        If no pellets are found, it tries to run away from all ghosts
        """
        low, high_x, high_y = 1, 29, 26
        if (
            self.state.mode == SCATTER
            and self.are_pellets_in_core() is True
        ):
            low = 5
            high_x = 23
            high_y = 23

        safe_pellets = [
            (x, y)
            for x in range(low, high_x + 1)
            for y in range(low, high_y + 1)
            if self.state.pelletAt(x, y)
            and self._is_pellet_safe((x, y))
            and (x, y) not in SUPER_PELLET_POSITIONS
        ]

        try:
            x, y = min(
                safe_pellets,
                key=lambda point: self.state.pacmanLoc.distance_to_point(point)
                - self.heuristic._cluster_heuristic(point),
            )
            closest_safe_pellet = LocationState(x, y, Directions.NONE)
            return closest_safe_pellet

        except Exception as e:
            print(f"Error in _find_closest_safe_pellet: {e}")
            return self._get_away_from_ghosts_when_cant_find_pellets()

    
    def next_move_in_direction(self, 
        current_location, direction):
        row, col = current_location.row, current_location.col
        if direction == Directions.UP:
            col += 1
        elif direction == Directions.DOWN:
            col -= 1
        elif direction == Directions.LEFT:
            row -= 1
        elif direction == Directions.RIGHT:
            row += 1
        new_location = LocationState(row, col, Directions.NONE)
        return new_location
    
    def _get_away_from_ghosts_when_cant_find_pellets(self):
        print("No pellets found, running away from ghosts")
        try:
            ghost_plans = [
                self.next_move_in_direction(g.location, g.guessPlan(self.state))
                for g in self.state.ghosts
            ]

            all_possible_moves = map(
                lambda d: self.next_move_in_direction(self.state.pacmanLoc, d),
                [Directions.UP, Directions.DOWN, Directions.LEFT, Directions.RIGHT],
            )
            # Remove any moves that hit a wall or a ghost is planning to move to
            valid_moves = filter(
                lambda loc: not self.state.wallAt(loc.row, loc.col)
                and loc not in ghost_plans,
                all_possible_moves,
            )

            # If there are no possible moves, stay in the current location
            if not valid_moves:
                return self.state.pacmanLoc

            normal_ghosts = [g for g in self.state.ghosts if not g.isFrightened()]
            best_move = max(
                valid_moves,
                key=lambda move: min(
                    move.distance_to(g.location) for g in normal_ghosts
                ),
            )

            return best_move
        except Exception as e:
            print(f"Error in _get_away_from_ghosts_when_cant_find_pellets: {e}")
            return self.state.pacmanLoc

    def _get_next_move(self) -> Directions:
        target_location = self._get_target()
        # need to insert the target logic here.
        target = (target_location.row, target_location.col)
        start = (self.state.pacmanLoc.row, self.state.pacmanLoc.col)
        path = self._algo(start, target)
        if path is not None and len(path) > 0:
            _move = path[0]
            move = self.location_to_direction(start, _move)
            return move

        print("No path found")
        return Directions.NONE

    def location_to_direction(self, p, n):
        try:
            if p[0] == n[0]:
                if p[1] < n[1]:
                    return Directions.RIGHT
                else:
                    return Directions.LEFT
            else:
                if p[0] < n[0]:
                    return Directions.DOWN
                else:
                    return Directions.UP
        except:
            return Directions.NONE
    
    def _algo(self, start, target):
        open_list: list[Node] = list()
        closed_set = set()
        head = Node(start, None)
        head.g = 0
        head.h = self.heuristic.get_overall_heuristic(start, target)
        head.f = head.h

        heapq.heappush(open_list, head)

        while open_list:
            curr = heapq.heappop(open_list)
            if curr.position == target:
                path: list[tuple[int, int]] = []
                while curr.position != start:
                    try:
                        path.append(curr.position)
                        curr = curr.parent
                    except Exception as e:
                        print(f"Error: {e}")
                        break
                path.reverse()
                return path

            closed_set.add((curr.position[0], curr.position[1]))
            all_neighbors = map(
                lambda dir: (curr.position[0] + dir[0], curr.position[1] + dir[1]),
                [(1, 0), (-1, 0), (0, 1), (0, -1)],
            )

            valid_neighbors = filter(
                lambda pos: not self.state.wallAt(pos[0], pos[1]),
                all_neighbors,
            )

            for neighbor in valid_neighbors:
                if (neighbor[0], neighbor[1]) in closed_set:
                    continue
                node = Node(neighbor, curr)
                node.g = curr.g + 1
                node.h = self.heuristic.get_overall_heuristic(neighbor, target)
                node.f = node.g + node.h
                heapq.heappush(open_list, node)

        return None

    def decision(self):
        self.hc_move = None
        if self.state.currLives == 3 and self.left_count > 0:
            self.left_count -= 1
            self.hc_move = Directions.LEFT
        elif self.state.currLives == 2 and self.right_count > 0:
            self.right_count -= 1
            self.hc_move = Directions.RIGHT
        
        next_move = (
            self.hc_move if self.hc_move is not None else self._get_next_move()
        )

        return next_move

class Node:
    def __init__(self, position, parent=None):
        self.position = position
        self.parent = parent
        self.g = 0  # Cost from start node to current node
        self.h = 0  # Heuristic cost (estimated cost to reach goal)
        self.f = 0  # Total cost: g + h

    # heap sorting based on 'f' values
    def __lt__(self, other):
        return self.f < other.f

def distance(x, y):
    return abs(x[0]- y[0]) + abs(x[1] - y[1])




###############################################################################
#                                   Usage                                   #
###############################################################################

if __name__ == "__main__":
    env = PacmanEnv()
    obs = env.reset()
    done = False
    total_reward = 0.0
    decisionM = DecisionModule(env.game_state)
    while not done:
        # For demonstration, pick a random action
        # action = env.action_space.sample()  # random from 0..4
        action = decisionM.decision()
        obs, rew, done, terminate, info = env.step(action)
        total_reward += rew

        # env.render()
        render_game(env.game_state)
        

    print("Episode finished. Total reward =", total_reward)
    env.close()