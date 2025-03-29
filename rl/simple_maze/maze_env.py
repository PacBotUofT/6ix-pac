from constants import *
from A_star import AStarNavigator
from typing import Optional
import numpy as np
import gymnasium as gym
from gymnasium.spaces import Discrete, Box

import pygame
from grid import grid

import math
GRID_SIZE = 20  
GRID_WIDTH = len(grid)  
GRID_HEIGHT = len(grid[0]) 
WINDOW_WIDTH = GRID_WIDTH * GRID_SIZE
WINDOW_HEIGHT = GRID_HEIGHT * GRID_SIZE


class MazeEnv(gym.Env):
    def __init__(self, grid, max_steps = 1000, rend = False):
        self.navigator = AStarNavigator()
        self._max_episode_steps = max_steps
        grid = np.array(grid)
        self.grid = grid
    
        walls_channel = (grid == I).astype(np.float32)
        pellets_channel = (grid == o).astype(np.float32)
        agent_channel = np.zeros(grid.shape, dtype=np.float32)
        
        self.initial_state = np.stack([pellets_channel, walls_channel, agent_channel], axis=0)
        self.pacman_x, self.pacman_y = 14, 7
        self.total_pellets = np.count_nonzero(grid == o)
        
        self.actions = {0: (-1, 0), 1: (1, 0), 2: (0, -1), 3: (0, 1)}
        self.rend = rend
        self.reset(seed=777)
        
        self.legal_positions = np.argwhere(self.state[0] == 1)  # Get all coordinates where state[0] is 1
        self.observation_space = Box(low=0, high=1, shape= self.state.shape, dtype=np.float32)
        self.action_space = Discrete(4)
        
        if self.rend:
            self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
            pygame.display.set_caption("6ix-pac")
            self.clock = pygame.time.Clock()
            
    
    def reset(self, seed: Optional[int] = None, options: Optional[dict] = None):
        # Initialize or reset the game grid here
        super().reset(seed=seed)
        self.state = np.copy(self.initial_state)
        self.remaining_pellets = self.total_pellets
        self.steps = 0
        self.score = 0
        self.pacman_x, self.pacman_y = 14, 7
        self.old_pacman_x, self.old_pacman_y = self.pacman_x, self.pacman_y
        self.state[2, self.pacman_x, self.pacman_y] = 1
        if(self.state[0, self.pacman_x, self.pacman_y]):
            print('!!!!!')
            self.state[0, self.pacman_x, self.pacman_y] = 0
            self.remaining_pellets -= 1
        if self.rend:
            self.start_time = pygame.time.get_ticks() 
            
        return self.state.copy(), {}
    

    def random_reset(self):
        # Initialize or reset the game grid here
        self.state = np.copy(self.initial_state)
        self.remaining_pellets = self.total_pellets
        self.steps = 0
        
        random_position = self.legal_positions[np.random.choice(len(self.legal_positions))]  # Select a random legal position
        
        # Set Pacman's position to this random legal location
        self.pacman_x, self.pacman_y = random_position
        self.state[2, self.pacman_x, self.pacman_y] = 1
        
        # If there's a pellet at the starting position, remove it and update the pellet count
        if self.state[0, self.pacman_x, self.pacman_y] == 1:
            self.state[0, self.pacman_x, self.pacman_y] = 0
            self.remaining_pellets -= 1
    
        return self.state.copy()
    
    def step(self, action):
        if isinstance(action, np.ndarray):
            action = int(action.item())  # Convert single-element array to integer
        if self.steps >= self._max_episode_steps:
            return self.state.copy(), -0.03, True, True, {'timeout': True}  # Timeout termination -100

        move_x, move_y = self.actions[action]
        new_x, new_y = self.pacman_x + move_x, self.pacman_y + move_y
        
        self.steps += 1

        # Check bounds
        if not (0 <= new_x < len(self.grid) and 0 <= new_y < len(self.grid[0])): 
            return self.state.copy(), -1, False, False, {}

        # Check wall
        if self.state[1, new_x, new_y]:
            return self.state.copy(), -1, False, False, {}

        # Move Pac-Man
        if self.state[0, new_x, new_y]:
            self.state[0, new_x, new_y] = 0  # Eat the pellet
            reward = 1
            self.score += 10
            self.remaining_pellets -= 1
            if self.remaining_pellets == 0:
                reward += 10  # Large bonus for eating all pellets
        else:
            reward = -0.03

        self.state[2, self.pacman_x, self.pacman_y] = 0  # move
        self.old_pacman_x, self.old_pacman_y = self.pacman_x, self.pacman_y
        
        self.pacman_x, self.pacman_y = new_x, new_y
        self.state[2, self.pacman_x, self.pacman_y] = 1
        

        # Check if game is over
        done = self.remaining_pellets == 0
        return self.state.copy(), reward, done, False, {}

    def A_star_move(self):
        return self.navigator.get_next_coordinate(self.state, (self.pacman_x, self.pacman_y))
    
    def close(self):
        return
        
    def render(self):    
        current_time = pygame.time.get_ticks()
        elapsed_time = (current_time - self.start_time) // 1000 
        self.screen.fill(BLACK)
        orientation_angle = 0
        if self.old_pacman_x > self.pacman_x:
            orientation_angle = 180
        elif self.old_pacman_x < self.pacman_x:
            orientation_angle = 0
        elif self.old_pacman_y > self.pacman_y:
            orientation_angle = -90
        elif self.old_pacman_y < self.pacman_y:
            orientation_angle = 90
            
    
        # Draw the grid
        for row in range(GRID_WIDTH):
            for col in range(GRID_HEIGHT):
                cell_x = row * GRID_SIZE
                cell_y = col * GRID_SIZE
                if self.state[1, row, col]:#wall
                    pygame.draw.rect(self.screen, BLUE, (cell_x, cell_y, 19, 19))
                elif self.state[0, row, col]:
                    pygame.draw.circle(self.screen, WHITE, (cell_x + GRID_SIZE // 2, cell_y + GRID_SIZE // 2), 5)
                else:
                    pygame.draw.rect(self.screen, BLACK, (cell_x, cell_y, GRID_SIZE, GRID_SIZE))


        # Draw Pac-Man body
        pacman_radius = GRID_SIZE // 2 - 2 
        pacman_rect = pygame.Rect(self.pacman_x * GRID_SIZE, self.pacman_y * GRID_SIZE, GRID_SIZE, GRID_SIZE)
        pygame.draw.circle(self.screen, YELLOW, (self.pacman_x * GRID_SIZE + GRID_SIZE // 2, self.pacman_y * GRID_SIZE + GRID_SIZE // 2), pacman_radius)

        # Draw Pac-Man mouth
        mouth_points = [(self.pacman_x * GRID_SIZE + GRID_SIZE // 2, self.pacman_y * GRID_SIZE + GRID_SIZE // 2)]
        mouth_angle = 40 
        for angle in range(orientation_angle - mouth_angle, orientation_angle + mouth_angle + 1):
            x = self.pacman_x * GRID_SIZE + GRID_SIZE // 2 + pacman_radius * math.cos(math.radians(angle))
            y = self.pacman_y * GRID_SIZE + GRID_SIZE // 2 + pacman_radius * math.sin(math.radians(angle))
            mouth_points.append((x, y))

        mouth_points.append((self.pacman_x * GRID_SIZE + GRID_SIZE // 2, self.pacman_y * GRID_SIZE + GRID_SIZE // 2))
        pygame.draw.polygon(self.screen, BLACK, mouth_points)

        font = pygame.font.Font(None, 24)
        score_text = font.render(f"Score: {self.score}", True, WHITE)
        self.screen.blit(score_text, (4, 16*17))

        time_text = font.render("Time:", True, WHITE)
        self.screen.blit(time_text, (4, 340))
        time_text = font.render(f"{elapsed_time} seconds", True, WHITE)
        self.screen.blit(time_text, (4, 370))

        pygame.display.flip()

        self.clock.tick(2)
            
