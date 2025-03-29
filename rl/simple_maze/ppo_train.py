
from datetime import datetime
import gymnasium as gym
import os, shutil
import argparse
import torch

from maze_env import MazeEnv
from torch.distributions import Categorical
import numpy as np
import torch
import copy
import math
from grid import grid

import torch
import torch.nn as nn
from torch.optim import Adam
import torch.nn.functional as F
import sys

class Actor(nn.Module):
    def __init__(self, input_shape, action_dim, net_width):
        """
        input_shape: Tuple (channels, height, width) for grid input
        action_dim: Number of discrete actions
        net_width: Number of neurons in fully connected layers
        """
        super(Actor, self).__init__()
        self.conv1 = nn.Conv2d(input_shape[0], 32, kernel_size=3, stride=1, padding=1)
        self.conv2 = nn.Conv2d(32, 64, kernel_size=3, stride=1, padding=1)
        self.conv3 = nn.Conv2d(64, 128, kernel_size=3, stride=1, padding=1)
        
        # Compute the flattened size of the convolutional output dynamically
        with torch.no_grad():
            dummy_input = torch.zeros(1, *input_shape)
            self.fc_input_dim = self._get_conv_output(dummy_input)

        # Add a linear layer to compress to 128 dimensions
        self.compress_layer = nn.Linear(self.fc_input_dim, 128)
        self.fc1 = nn.Linear(128, net_width)
        self.fc2 = nn.Linear(net_width, net_width)
        self.fc3 = nn.Linear(net_width, action_dim)

    def _get_conv_output(self, x):
        x = self.conv1(x)
        x = self.conv2(x)
        x = self.conv3(x)
        return x.numel()

    def forward(self, state):
        """
        state: Tensor of shape (batch_size, channels, height, width)
        """
        x = F.relu(self.conv1(state))
        x = F.relu(self.conv2(x))
        x = F.relu(self.conv3(x))
        x = torch.flatten(x, start_dim=1)  # Flatten all dimensions except batch
        
        # Compress to 128 dimensions
        x = F.relu(self.compress_layer(x))

        x = torch.tanh(self.fc1(x))
        x = torch.tanh(self.fc2(x))
        return x

    def pi(self, state, softmax_dim=1):
        """
        state: Tensor of shape (batch_size, channels, height, width)
        """
        n = self.forward(state)
        prob = F.softmax(self.fc3(n), dim=softmax_dim)
        return prob

class Critic(nn.Module):
    def __init__(self, input_shape, net_width):
        """
        input_shape: Tuple (channels, height, width) for grid input
        action_dim: Number of discrete actions
        net_width: Number of neurons in fully connected layers
        """
        super(Critic, self).__init__()
        self.conv1 = nn.Conv2d(input_shape[0], 32, kernel_size=3, stride=1, padding=1)
        self.conv2 = nn.Conv2d(32, 64, kernel_size=3, stride=1, padding=1)
        self.conv3 = nn.Conv2d(64, 128, kernel_size=3, stride=1, padding=1)
        
        # Compute the flattened size of the convolutional output dynamically
        with torch.no_grad():
            dummy_input = torch.zeros(1, *input_shape)
            self.fc_input_dim = self._get_conv_output(dummy_input)

        # Add a linear layer to compress to 128 dimensions
        self.compress_layer = nn.Linear(self.fc_input_dim, 128)
        self.fc1 = nn.Linear(128, net_width)
        self.fc2 = nn.Linear(net_width, net_width)
        self.fc3 = nn.Linear(net_width, 1)

    def _get_conv_output(self, x):
        x = self.conv1(x)
        x = self.conv2(x)
        x = self.conv3(x)
        return x.numel()

    def forward(self, state):
        """
        state: Tensor of shape (batch_size, channels, height, width)
        """
        x = F.relu(self.conv1(state))
        x = F.relu(self.conv2(x))
        x = F.relu(self.conv3(x))
        x = torch.flatten(x, start_dim=1)  # Flatten all dimensions except batch
        
        # Compress to 128 dimensions
        x = F.relu(self.compress_layer(x))
        x = F.relu(self.fc1(x))
        x = F.relu(self.fc2(x))
        v = self.fc3(x)
        return v

def evaluate_policy(env, agent, turns = 3):
    total_scores = 0
    for j in range(turns):
        s, info = env.reset()
        done = False
        while not done:
            # Take deterministic actions at test time
            a, logprob_a = agent.select_action(s, deterministic=True)
            s_next, r, dw, tr, info = env.step(a)
            done = (dw or tr)

            total_scores += r
            s = s_next
    return int(total_scores/turns)

def str2bool(v):
    '''transfer str to bool for argparse'''
    if isinstance(v, bool):
        return v
    if v.lower() in ('yes', 'True','true','TRUE', 't', 'y', '1'):
        return True
    elif v.lower() in ('no', 'False','false','FALSE', 'f', 'n', '0'):
        return False
    else:
        print('Wrong Input.')
        raise
    
class PPO_discrete():
    def __init__(self, **kwargs):
        # Init hyperparameters for PPO agent, just like "self.gamma = opt.gamma, self.lambd = opt.lambd, ..."
        self.__dict__.update(kwargs)

        '''Build Actor and Critic'''
        self.actor = Actor(self.state_dim, self.action_dim, self.net_width).to(self.dvc)
        self.actor_optimizer = torch.optim.Adam(self.actor.parameters(), lr=self.lr)
        self.critic = Critic(self.state_dim, self.net_width).to(self.dvc)
        self.critic_optimizer = torch.optim.Adam(self.critic.parameters(), lr=self.lr)

        '''Build Trajectory holder'''
        self.s_hoder = np.zeros((self.T_horizon, *self.state_dim), dtype=np.float32)
        self.a_hoder = np.zeros((self.T_horizon, 1), dtype=np.int64)
        self.r_hoder = np.zeros((self.T_horizon, 1), dtype=np.float32)
        self.s_next_hoder = np.zeros((self.T_horizon, *self.state_dim), dtype=np.float32)
        self.logprob_a_hoder = np.zeros((self.T_horizon, 1), dtype=np.float32)
        self.done_hoder = np.zeros((self.T_horizon, 1), dtype=np.bool_)
        self.dw_hoder = np.zeros((self.T_horizon, 1), dtype=np.bool_)

    def select_action(self, s, deterministic):
        s = torch.tensor(s, dtype=torch.float32).unsqueeze(0).to(self.dvc)
        with torch.no_grad():
            pi = self.actor.pi(s, softmax_dim=1)
            if deterministic:
                a = torch.argmax(pi.squeeze(0)).item()
                return a, None
            else:
                m = Categorical(pi.squeeze(0))
                a = m.sample().item()
                pi_a = pi.squeeze(0)[a].item()
                return a, pi_a

    def train(self):
        self.entropy_coef *= self.entropy_coef_decay #exploring decay
        '''Prepare PyTorch data from Numpy data'''
        s = torch.from_numpy(self.s_hoder).to(self.dvc)
        a = torch.from_numpy(self.a_hoder).to(self.dvc)
        r = torch.from_numpy(self.r_hoder).to(self.dvc)
        s_next = torch.from_numpy(self.s_next_hoder).to(self.dvc)
        old_prob_a = torch.from_numpy(self.logprob_a_hoder).to(self.dvc)
        done = torch.from_numpy(self.done_hoder).to(self.dvc)
        dw = torch.from_numpy(self.dw_hoder).to(self.dvc)
        
        ''' Use TD+GAE+LongTrajectory to compute Advantage and TD target'''
        with torch.no_grad():
            vs = self.critic(s)
            vs_ = self.critic(s_next)

            '''dw(dead and win) for TD_target and Adv'''
            deltas = r + self.gamma * vs_ * (~dw) - vs
            deltas = deltas.cpu().flatten().numpy()
            adv = [0]

            '''done for GAE'''
            for dlt, done in zip(deltas[::-1], done.cpu().flatten().numpy()[::-1]):
                advantage = dlt + self.gamma * self.lambd * adv[-1] * (~done)
                adv.append(advantage)
            adv.reverse()
            adv = copy.deepcopy(adv[0:-1])
            adv = torch.tensor(adv).unsqueeze(1).float().to(self.dvc)
            td_target = adv + vs
            if self.adv_normalization:
                adv = (adv - adv.mean()) / ((adv.std() + 1e-4))  #sometimes helps

        """PPO update"""
        #Slice long trajectopy into short trajectory and perform mini-batch PPO update
        optim_iter_num = int(math.ceil(s.shape[0] / self.batch_size))

        for _ in range(self.K_epochs):
            #Shuffle the trajectory, Good for training
            perm = np.arange(s.shape[0])
            np.random.shuffle(perm)
            perm = torch.LongTensor(perm).to(self.dvc)
            s, a, td_target, adv, old_prob_a = \
                s[perm].clone(), a[perm].clone(), td_target[perm].clone(), adv[perm].clone(), old_prob_a[perm].clone()

            '''mini-batch PPO update'''
            
            for i in range(optim_iter_num):
                index = slice(i * self.batch_size, min((i + 1) * self.batch_size, s.shape[0]))

                '''actor update'''
                prob = self.actor.pi(s[index], softmax_dim=1)
                entropy = Categorical(prob).entropy().sum(0, keepdim=True)
                prob_a = prob.gather(1, a[index])
                ratio = torch.exp(torch.log(prob_a) - torch.log(old_prob_a[index]))  # a/b == exp(log(a)-log(b))

                surr1 = ratio * adv[index]
                surr2 = torch.clamp(ratio, 1 - self.clip_rate, 1 + self.clip_rate) * adv[index]
                a_loss = -torch.min(surr1, surr2) - self.entropy_coef * entropy

                self.actor_optimizer.zero_grad()
                a_loss.mean().backward()
                torch.nn.utils.clip_grad_norm_(self.actor.parameters(), 40)
                self.actor_optimizer.step()

                '''critic update'''
                c_loss = (self.critic(s[index]) - td_target[index]).pow(2).mean()
                for name, param in self.critic.named_parameters():
                    if 'weight' in name:
                        c_loss += param.pow(2).sum() * self.l2_reg

                self.critic_optimizer.zero_grad()
                c_loss.backward()
                self.critic_optimizer.step()
                
                # print(f"Critic Loss: {c_loss.item():.6f}")
                # if c_loss.item() < 1e-3:
                #     print(f"Critic loss. Stopping training.")
                #     self.save(000)
                #     sys.exit()
                

    def put_data(self, s, a, r, s_next, logprob_a, done, dw, idx):
        self.s_hoder[idx] = s
        self.a_hoder[idx] = a
        self.r_hoder[idx] = r
        self.s_next_hoder[idx] = s_next
        self.logprob_a_hoder[idx] = logprob_a
        self.done_hoder[idx] = done
        self.dw_hoder[idx] = dw

    def save(self, episode):
        torch.save(self.critic.state_dict(), "./model/ppo_critic{}.pth".format(episode))
        torch.save(self.actor.state_dict(), "./model/ppo_actor{}.pth".format(episode))

    def load(self, episode):
        self.critic.load_state_dict(torch.load("./model_best/ppo_critic{}.pth".format(2830000), map_location=self.dvc))
        self.actor.load_state_dict(torch.load("./model_best/ppo_actor{}.pth".format(2830000), map_location=self.dvc)) #50000
        print("loaded")



'''Hyperparameter Setting'''
parser = argparse.ArgumentParser()
parser.add_argument('--dvc', type=str, default='cuda', help='running device: cuda or cpu')
parser.add_argument('--EnvIdex', type=int, default=0, help='CP-v1, LLd-v2')
parser.add_argument('--write', type=str2bool, default=True, help='Use SummaryWriter to record the training')
parser.add_argument('--render', type=str2bool, default=False, help='Render or Not')
parser.add_argument('--Loadmodel', type=str2bool, default=False, help='Load pretrained model or Not')
parser.add_argument('--ModelIdex', type=int, default=600000, help='which model to load')

parser.add_argument('--seed', type=int, default=42, help='random seed') #209
parser.add_argument('--T_horizon', type=int, default=4096, help='lenth of long trajectory') #2048 4096
parser.add_argument('--Max_train_steps', type=int, default=5e7, help='Max training steps')
parser.add_argument('--save_interval', type=int, default=1e5, help='Model saving interval, in steps.')
parser.add_argument('--eval_interval', type=int, default=5e3, help='Model evaluating interval, in steps.')

parser.add_argument('--gamma', type=float, default=0.99, help='Discounted Factor') #0.99 995
parser.add_argument('--lambd', type=float, default=0.95, help='GAE Factor') #GAE 98
parser.add_argument('--clip_rate', type=float, default=0.15, help='PPO Clip rate') #0.2
parser.add_argument('--K_epochs', type=int, default=5, help='PPO update times') #6
parser.add_argument('--net_width', type=int, default=64, help='Hidden net width')
parser.add_argument('--lr', type=float, default=5e-5, help='Learning rate') #5e-5 #1e-4 5e-5
parser.add_argument('--l2_reg', type=float, default=1e-5, help='L2 regulization coefficient for Critic') #0 #1e-5
parser.add_argument('--batch_size', type=int, default=512, help='lenth of sliced trajectory') #64 128 256
parser.add_argument('--entropy_coef', type=float, default=0.01, help='Entropy coefficient of Actor')#0.01
parser.add_argument('--entropy_coef_decay', type=float, default=0.99, help='Decay rate of entropy_coef')
parser.add_argument('--adv_normalization', type=str2bool, default=True, help='Advantage normalization') #False
opt = parser.parse_args()
opt.dvc = torch.device(opt.dvc) # from str to torch.device
print(opt)

def main():
    # Build Training Env and Evaluation Env
    env = MazeEnv(grid)
    eval_env = MazeEnv(grid)
    opt.state_dim = env.observation_space.shape
    opt.action_dim = env.action_space.n
    opt.max_e_steps = env._max_episode_steps

    # Seed Everything
    env_seed = opt.seed
    torch.manual_seed(opt.seed)
    torch.cuda.manual_seed(opt.seed)
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.benchmark = False
    print("Random Seed: {}".format(opt.seed))

    print('Env:',' Pac ','  state_dim:',opt.state_dim,'  action_dim:',opt.action_dim,'   Random Seed:',opt.seed, '  max_e_steps:',opt.max_e_steps)
    print('\n')

    # Use tensorboard to record training curves
    if opt.write:
        from torch.utils.tensorboard import SummaryWriter
        writer = SummaryWriter(comment="-" + "ppo_pac")  
        

    if not os.path.exists('model'): os.mkdir('model')
    agent = PPO_discrete(**vars(opt))
    if opt.Loadmodel: agent.load(opt.ModelIdex)
    # agent.actor.load_state_dict(torch.load("./imitation_models/ppo_imitation.pth", map_location=agent.dvc))
    # for param in agent.actor.parameters():
    #     param.requires_grad = False



    if opt.render:
        while True:
            ep_r = evaluate_policy(env, agent, turns=1)
            print(f'Env: Pac, Episode Reward:{ep_r}')
    else:
        traj_lenth, total_steps = 0, 0
        while total_steps < opt.Max_train_steps:
            s, info = env.reset(seed=env_seed)  # Do not use opt.seed directly, or it can overfit to opt.seed
            env_seed += 1
            done = False

            '''Interact & trian'''
            while not done:
                '''Interact with Env'''
                a, logprob_a = agent.select_action(s, deterministic=False) # use stochastic when training
                s_next, r, dw, tr, info = env.step(a) # dw: dead&win; tr: truncated
                if r <=-100: r = -30  #good for LunarLander
                done = (dw or tr)

                '''Store the current transition'''
                agent.put_data(s, a, r, s_next, logprob_a, done, dw, idx = traj_lenth)
                s = s_next

                traj_lenth += 1
                total_steps += 1

                '''Update if its time'''
                if traj_lenth % opt.T_horizon == 0:
                    agent.train()
                    traj_lenth = 0

                '''Record & log'''
                if total_steps % opt.eval_interval == 0:
                    score = evaluate_policy(eval_env, agent, turns=3) # evaluate the policy for 3 times, and get averaged result
                    if opt.write: writer.add_scalar('ep_r', score, global_step=total_steps)
                    print('EnvName:', ' Pac ','seed:',opt.seed,'steps: {}k'.format(int(total_steps/1000)),'score:', score)
                    if(score >= 254):
                        agent.save(total_steps)
                    

                '''Save model'''
                if total_steps % opt.save_interval==0:
                    agent.save(total_steps)

        env.close()
        eval_env.close()

if __name__ == '__main__':
    main()