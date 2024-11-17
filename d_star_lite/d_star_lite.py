from grid import grid
import numpy as np
from typing import Dict, List, Tuple
from priority_queue import Priority, PriorityQueue

class DStarLite():
    def __init__(self, grid, start: Tuple[int], goal: Tuple[int]):
        self.grid = grid
        self.start_s = start
        self.goal_s = goal
        self.last_s = start

        self.u = PriorityQueue()
        self.km = 0
        self.rhs = np.full(shape=grid.shape, fill_value=np.inf)
        self.g = self.rhs.copy()
        self.rhs[self.goal_s] = 0
        self.u.add_node(self.goal_s, self.calculate_key(self.goal_s))

    def heuristic(self, p, q):
        return np.linalg.norm(np.array(p) - np.array(q), ord=1)

    def calculate_key(self, s):
        g_rhs = min(self.g[s], self.rhs[s])
        k1 = g_rhs + self.heuristic(self.start_s, s) + self.km
        k2 = g_rhs
        return Priority(k1, k2)

    # def update_node(self, s):
    #     if s != self.goal_s:
    #         self.rhs[s] = 


if __name__=="__main__":
    algo = DStarLite(grid, start=(1, 1), goal=(26, 30))
