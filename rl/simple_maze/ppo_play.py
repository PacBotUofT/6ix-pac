
from datetime import datetime
import gymnasium as gym
import torch


from torch.distributions import Categorical
import numpy as np
import torch
import math
from maze_env import MazeEnv
from grid import grid

import torch
import torch.nn as nn
from torch.optim import Adam
import torch.nn.functional as F


from ppo_train import Actor

# DO NOT MODIFY THIS FILE

import pygame
import sys
import math
from grid import grid

import numpy as np

import torch
import torch.nn as nn

device = torch.device("cpu")

pygame.init()

env = MazeEnv(grid, rend=True)

done = False

# Load PPO Actor model
input_shape = env.observation_space.shape  # Expecting (channels, height, width)
action_dim = env.action_space.n  # Discrete action space

# Initialize the PPO Actor model
net = Actor(input_shape=input_shape, action_dim=action_dim, net_width=64).to(device)
model_path = "ppo_model/ppo_actor3400000.pth" 
net.load_state_dict(torch.load(model_path, map_location=device))
net.eval()  # Set to evaluation mode


new_state, _ = env.reset()

while not done:
    
    
    state_a = np.array([new_state], copy=False)
    state_tensor = torch.tensor(state_a, dtype=torch.float32).to(device)

    # Select action using PPO Actor model
    with torch.no_grad():
        action_prob = net.pi(state_tensor, softmax_dim=1)
        action = torch.argmax(action_prob, dim=1).item()  

    new_state, reward, done, _, _ = env.step(action)
    env.render()
    
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            done = True


while True:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()
            
