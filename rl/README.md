# Reinforcement Learning

This repository contains reinforcement learning environment

## Subfolders

### `simple_maze/`
- Run `play_ppo.py` to see how PPO (Proximal Policy Optimizaion) tries to collect all pellets in the shortest possible time. 
- Only uses normal training (no parallel environments, no stacked history, no additional information beyond the location of Pac-Man, pellets, and walls). Training continues only until it can collect all pellets with a path shorter than a standard A* search that collects the closest pellets. Feel free to implement AI or search algorithms for better benchmarking.

### `pac/`
- This is a Pac-Man environment translated from the Go game engine.
- Unlike the original Go implementation, it does **not** use channels for communication and does **not** rely on threading. This makes it a better way to test performance.
- **Note1:** Currently, the decision module does **not** have a time limit for making an action, should be implemented in the future.
- **Note2:** The frightened ghost currently moves randomly. If using it in training, might need to seed the random behavior for consistency.

## Warning
- The code is currently unorganized and has yet to be cleaned up.
- Some naming and implementations might be different compared to the original Python code. For example, the Location class in the original code has been replaced with LocationState.

## Dependencies
TBD (gym, numpy, torch etc)



