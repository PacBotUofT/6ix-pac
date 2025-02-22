import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
from collections import deque, namedtuple
import random
import asyncio
from typing import List, Tuple, Optional
from gameState import GameState, Directions, Location, GameModes
import copy

Experience = namedtuple('Experience', ['state', 'action', 'reward', 'next_state', 'done'])

class NoisyLinear(nn.Module):
    def __init__(self, in_features, out_features, std_init=0.5):
        super(NoisyLinear, self).__init__()
        self.in_features = in_features
        self.out_features = out_features
        self.std_init = std_init
        
        self.weight_mu = nn.Parameter(torch.empty(out_features, in_features))
        self.weight_sigma = nn.Parameter(torch.empty(out_features, in_features))
        self.register_buffer('weight_epsilon', torch.empty(out_features, in_features))
        
        self.bias_mu = nn.Parameter(torch.empty(out_features))
        self.bias_sigma = nn.Parameter(torch.empty(out_features))
        self.register_buffer('bias_epsilon', torch.empty(out_features))
        
        self.reset_parameters()
        self.reset_noise()
    
    def reset_parameters(self):
        mu_range = 1 / np.sqrt(self.in_features)
        self.weight_mu.data.uniform_(-mu_range, mu_range)
        self.weight_sigma.data.fill_(self.std_init / np.sqrt(self.in_features))
        self.bias_mu.data.uniform_(-mu_range, mu_range)
        self.bias_sigma.data.fill_(self.std_init / np.sqrt(self.out_features))
    
    def reset_noise(self):
        epsilon_in = self._scale_noise(self.in_features)
        epsilon_out = self._scale_noise(self.out_features)
        self.weight_epsilon.copy_(epsilon_out.outer(epsilon_in))
        self.bias_epsilon.copy_(epsilon_out)
    
    def _scale_noise(self, size):
        x = torch.randn(size)
        return x.sign().mul_(x.abs().sqrt_())
    
    def forward(self, x):
        if self.training:
            weight = self.weight_mu + self.weight_sigma * self.weight_epsilon
            bias = self.bias_mu + self.bias_sigma * self.bias_epsilon
        else:
            weight = self.weight_mu
            bias = self.bias_mu
        return F.linear(x, weight, bias)

class RainbowNetwork(nn.Module):
    def __init__(self, state_size, action_size, num_atoms=51, v_min=-10, v_max=10):
        super(RainbowNetwork, self).__init__()
        self.state_size = state_size
        self.action_size = action_size
        self.num_atoms = num_atoms
        self.v_min = v_min
        self.v_max = v_max
        self.supports = torch.linspace(v_min, v_max, num_atoms)
        self.delta_z = (v_max - v_min) / (num_atoms - 1)
        
        self.features = nn.Sequential(
            nn.Linear(state_size, 128),
            nn.ReLU(),
            nn.Linear(128, 128),
            nn.ReLU()
        )
        
        self.advantage = nn.Sequential(
            NoisyLinear(128, 128),
            nn.ReLU(),
            NoisyLinear(128, action_size * num_atoms)
        )
        
        self.value = nn.Sequential(
            NoisyLinear(128, 128),
            nn.ReLU(),
            NoisyLinear(128, num_atoms)
        )
    
    def forward(self, x):
        batch_size = x.size(0)
        features = self.features(x)
        
        advantage = self.advantage(features).view(batch_size, self.action_size, self.num_atoms)
        value = self.value(features).view(batch_size, 1, self.num_atoms)
        
        q_dist = value + advantage - advantage.mean(dim=1, keepdim=True)
        q_dist = F.softmax(q_dist, dim=-1)
        
        return q_dist

class PrioritizedReplayBuffer:
    def __init__(self, capacity, alpha=0.6, beta_start=0.4, beta_frames=100000):
        self.capacity = capacity
        self.alpha = alpha
        self.beta_start = beta_start
        self.beta_frames = beta_frames
        self.frame = 1
        
        self.buffer = []
        self.priorities = np.zeros((capacity,), dtype=np.float32)
        self.position = 0
    
    def beta_by_frame(self, frame_idx):
        return min(1.0, self.beta_start + frame_idx * (1.0 - self.beta_start) / self.beta_frames)
    
    def push(self, experience):
        max_priority = self.priorities.max() if self.buffer else 1.0
        
        if len(self.buffer) < self.capacity:
            self.buffer.append(experience)
        else:
            self.buffer[self.position] = experience
        
        self.priorities[self.position] = max_priority
        self.position = (self.position + 1) % self.capacity
    
    def sample(self, batch_size):
        if len(self.buffer) == 0:
            return None
        
        priorities = self.priorities[:len(self.buffer)]
        probs = priorities ** self.alpha
        probs /= probs.sum()
        
        indices = np.random.choice(len(self.buffer), batch_size, p=probs)
        samples = [self.buffer[idx] for idx in indices]
        
        beta = self.beta_by_frame(self.frame)
        self.frame += 1
        
        weights = (len(self.buffer) * probs[indices]) ** (-beta)
        weights /= weights.max()
        
        return samples, indices, weights
    
    def update_priorities(self, indices, priorities):
        for idx, priority in zip(indices, priorities):
            self.priorities[idx] = priority

class RainbowAgent:
    def __init__(self, state_size, action_size):
        self.state_size = state_size
        self.action_size = action_size
        
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        
        self.num_atoms = 51
        self.v_min = -10
        self.v_max = 10
        self.gamma = 0.99
        self.n_step = 3
        
        self.policy_net = RainbowNetwork(state_size, action_size).to(self.device)
        self.target_net = RainbowNetwork(state_size, action_size).to(self.device)
        self.target_net.load_state_dict(self.policy_net.state_dict())
        
        self.optimizer = torch.optim.Adam(self.policy_net.parameters(), lr=0.0001)
        
        self.memory = PrioritizedReplayBuffer(100000)
        self.n_step_buffer = deque(maxlen=self.n_step)
        
        self.batch_size = 32
        self.target_update = 1000
        self.steps_done = 0
    
    def get_state(self, game_state: GameState):
        state = []
        
        state.extend([
            game_state.pacmanLoc.row / 31,
            game_state.pacmanLoc.col / 28,
            game_state.pacmanLoc.direction / 4 
        ])
        
        local_view = []
        pac_row, pac_col = game_state.pacmanLoc.row, game_state.pacmanLoc.col
        for row in range(pac_row - 2, pac_row + 3):
            for col in range(pac_col - 2, pac_col + 3):
                if row < 0 or row >= 31 or col < 0 or col >= 28:
                    local_view.extend([1, 0, 0, 0]) 
                else:
                    local_view.extend([
                        float(game_state.wallAt(row, col)),
                        float(game_state.pelletAt(row, col)),
                        float(game_state.superPelletAt(row, col)),
                        float(any(g.location.row == row and g.location.col == col 
                                for g in game_state.ghosts))
                    ])
        state.extend(local_view)
        
        for ghost in game_state.ghosts:
            rel_row = (ghost.location.row - pac_row) / 31
            rel_col = (ghost.location.col - pac_col) / 28
            dist = ((rel_row ** 2 + rel_col ** 2) ** 0.5)
            state.extend([
                rel_row,
                rel_col,
                dist,
                float(ghost.isFrightened()),
                ghost.frightSteps / 40 if ghost.isFrightened() else 0,
                ghost.spawning / 1,
                ghost.location.direction / 4 
            ])
        
        for pp_row, pp_col in [(3, 1), (3, 26), (23, 1), (23, 26)]:
            if game_state.superPelletAt(pp_row, pp_col):
                rel_row = (pp_row - pac_row) / 31
                rel_col = (pp_col - pac_col) / 28
                dist = ((rel_row ** 2 + rel_col ** 2) ** 0.5)
                state.extend([rel_row, rel_col, dist])
            else:
                state.extend([0, 0, 0])
        
        state.extend([
            game_state.currScore / 10000,  
            game_state.currLives / 3, 
            float(game_state.gameMode == GameModes.SCATTER),
            game_state.numPellets() / (31 * 28)
        ])
        
        return torch.FloatTensor(state).unsqueeze(0)
    
    def select_action(self, state):
        self.steps_done += 1
        
        with torch.no_grad():
            dist = self.policy_net(state)
            expected_value = (dist * self.policy_net.supports).sum(2)
            action = expected_value.max(1)[1].item()
        
        return action
    
    def optimize_model(self):
        if len(self.memory.buffer) < self.batch_size:
            return
        
        samples, indices, weights = self.memory.sample(self.batch_size)
        weights = torch.FloatTensor(weights).to(self.device)
        
        batch = Experience(*zip(*samples))
        
        state_batch = torch.cat(batch.state)
        action_batch = torch.LongTensor(batch.action).to(self.device)
        reward_batch = torch.FloatTensor(batch.reward).to(self.device)
        next_state_batch = torch.cat(batch.next_state)
        done_batch = torch.FloatTensor(batch.done).to(self.device)
        
        with torch.no_grad():
            next_dist = self.target_net(next_state_batch)
            next_action = (next_dist * self.target_net.supports).sum(2).max(1)[1]
            next_dist = next_dist[range(self.batch_size), next_action]
            
            t_z = reward_batch.unsqueeze(1) + (1 - done_batch.unsqueeze(1)) * (self.gamma ** self.n_step) * self.target_net.supports
            t_z = t_z.clamp(self.v_min, self.v_max)
            b = (t_z - self.v_min) / self.target_net.delta_z
            l = b.floor().long()
            u = b.ceil().long()
            
            l[(u > 0) * (l == u)] -= 1
            u[(l < (self.num_atoms - 1)) * (l == u)] += 1
            
            offset = torch.linspace(0, (self.batch_size - 1) * self.num_atoms, self.batch_size).long()\
                    .unsqueeze(1).expand(self.batch_size, self.num_atoms).to(self.device)
            
            proj_dist = torch.zeros(next_dist.size()).to(self.device)
            proj_dist.view(-1).index_add_(0, (l + offset).view(-1), (next_dist * (u.float() - b)).view(-1))
            proj_dist.view(-1).index_add_(0, (u + offset).view(-1), (next_dist * (b - l.float())).view(-1))
        
        dist = self.policy_net(state_batch)
        log_p = torch.log(dist[range(self.batch_size), action_batch])
        
        loss = -(proj_dist * log_p).sum(1)
        loss = (loss * weights).mean()
        
        self.memory.update_priorities(indices, loss.detach().cpu().numpy())
        
        self.optimizer.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(self.policy_net.parameters(), 10)
        self.optimizer.step()
        
        if self.steps_done % self.target_update == 0:
            self.target_net.load_state_dict(self.policy_net.state_dict())
            for param in self.policy_net.parameters():
                param.requires_grad = True
            self.policy_net.reset_noise()
            self.target_net.reset_noise()

class RainbowDecisionModule:
    def __init__(self, state: GameState, checkpoint_path: str = None):
        self.state = state
        self.agent = RainbowAgent(state_size=108, action_size=4)  
        self.action_map = {
            0: Directions.UP,
            1: Directions.DOWN,
            2: Directions.LEFT,
            3: Directions.RIGHT
        }
        self.previous_score = 0
        self.previous_state = None
        self.episode_rewards = []
        self.training_steps = 0
        self.best_score = float('-inf')
        
        if checkpoint_path:
            self.load_checkpoint(checkpoint_path)
    
    def save_checkpoint(self, path: str):
        checkpoint = {
            'policy_net_state_dict': self.agent.policy_net.state_dict(),
            'target_net_state_dict': self.agent.target_net.state_dict(),
            'optimizer_state_dict': self.agent.optimizer.state_dict(),
            'training_steps': self.training_steps,
            'best_score': self.best_score,
            'episode_rewards': self.episode_rewards
        }
        torch.save(checkpoint, path)
        print(f"ckpt saved to {path}")
    
    def load_checkpoint(self, path: str):
        try:
            checkpoint = torch.load(path)
            self.agent.policy_net.load_state_dict(checkpoint['policy_net_state_dict'])
            self.agent.target_net.load_state_dict(checkpoint['target_net_state_dict'])
            self.agent.optimizer.load_state_dict(checkpoint['optimizer_state_dict'])
            self.training_steps = checkpoint['training_steps']
            self.best_score = checkpoint['best_score']
            self.episode_rewards = checkpoint['episode_rewards']
            print(f"ckpt loaded from {path}")
        except Exception as e:
            print(f"ckpt loading is bugging: {e}")
    
    def evaluate(self, num_episodes: int = 10):
        self.agent.policy_net.eval()  
        eval_scores = []
        
        for episode in range(num_episodes):
            self.state.reset() 
            episode_reward = 0
            done = False
            
            while not done:
                current_state_tensor = self.agent.get_state(self.state)
                
                with torch.no_grad():
                    action_idx = self.agent.select_action(current_state_tensor)
                next_move = self.action_map[action_idx]
                
                self.state.queueAction(4, next_move)
                reward = self.get_reward(self.state, self.previous_state)
                episode_reward += reward
                
                done = not self.state.safetyCheck() or self.state.numPellets() == 0
                self.previous_state = copy.deepcopy(self.state)
            
            eval_scores.append(episode_reward)
            print(f"evaluation episode {episode + 1}/{num_episodes}: score = {episode_reward}")
        
        avg_score = sum(eval_scores) / len(eval_scores)
        print(f"average eval score: {avg_score}")
        self.agent.policy_net.train()
        return avg_score
        
    def get_reward(self, current_state: GameState, previous_state: GameState = None):
        """Enhanced reward function with sophisticated shaping"""
        base_reward = current_state.currScore - self.previous_score
        reward = base_reward
        
        if not current_state.safetyCheck():
            reward -= 500
            return reward
    
        if previous_state:
            if (previous_state.pelletAt(current_state.pacmanLoc.row, current_state.pacmanLoc.col) and 
                not current_state.pelletAt(current_state.pacmanLoc.row, current_state.pacmanLoc.col)):
                reward += 10
            
            if (previous_state.superPelletAt(current_state.pacmanLoc.row, current_state.pacmanLoc.col) and 
                not current_state.superPelletAt(current_state.pacmanLoc.row, current_state.pacmanLoc.col)):
                reward += 50
        
        pac_pos = (current_state.pacmanLoc.row, current_state.pacmanLoc.col)
        for ghost in current_state.ghosts:
            ghost_pos = (ghost.location.row, ghost.location.col)
            distance = ((pac_pos[0] - ghost_pos[0])**2 + (pac_pos[1] - ghost_pos[1])**2)**0.5
            
            if ghost.isFrightened():
                if distance < 5:  
                    reward += (5 - distance) * 20
            else:
                if distance < 3:  
                    reward -= (3 - distance) * 30

        if previous_state:
            prev_pellets = previous_state.numPellets()
            curr_pellets = current_state.numPellets()
            if prev_pellets > curr_pellets: 
                reward += 5 
            elif prev_pellets == curr_pellets: 
                reward -= 1 
        
        if current_state.numPellets() == 0:
            reward += 1000
        
        reward += 0.1
        
        self.previous_score = current_state.currScore
        return reward
    
    async def decisionLoop(self) -> None:
        episode = 0
        checkpoint_interval = 100 
        eval_interval = 50 
        
        while self.state.isConnected():
            episode_reward = 0
            episode_steps = 0
            self.previous_state = None
            
            while True:
                if self.state.gameMode == GameModes.PAUSED:
                    await asyncio.sleep(0.01)
                    continue
                
                self.state.lock()
                
                current_state_tensor = self.agent.get_state(self.state)
                action_idx = self.agent.select_action(current_state_tensor)
                next_move = self.action_map[action_idx]
                
                self.state.queueAction(4, next_move)
                await asyncio.sleep(0.01)
                
                reward = self.get_reward(self.state, self.previous_state)
                next_state_tensor = self.agent.get_state(self.state)
                done = not self.state.safetyCheck() or self.state.numPellets() == 0
                
                self.agent.memory.push(Experience(
                    current_state_tensor,
                    action_idx,
                    reward,
                    next_state_tensor,
                    done
                ))
                self.previous_state = copy.deepcopy(self.state)
                
                if len(self.agent.memory.buffer) >= self.agent.batch_size:
                    self.agent.optimize_model()
                    self.training_steps += 1
                
                episode_reward += reward
                episode_steps += 1
                
                self.state.unlock()
                
                if done:
                    break
                
                await asyncio.sleep(0.01)
            
            episode += 1
            self.episode_rewards.append(episode_reward)
            
            print(f"episode {episode}: steps = {episode_steps}, reward = {episode_reward}")
            
            if episode_reward > self.best_score:
                self.best_score = episode_reward
                self.save_checkpoint(f"checkpoints/best_model.pth")
            
            if episode % checkpoint_interval == 0:
                self.save_checkpoint(f"checkpoints/model_episode_{episode}.pth")
            
            if episode % eval_interval == 0:
                eval_score = self.evaluate(num_episodes=5)
                print(f"evaluation at episode {episode}: average score = {eval_score}")
            
            self.state.reset() 
            await asyncio.sleep(0.1)