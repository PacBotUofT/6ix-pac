import heapq
import numpy as np
import math
class AStarNavigator:
    def __init__(self):
        self.actions = {0: (-1, 0), 1: (1, 0), 2: (0, -1), 3: (0, 1)}

    @staticmethod
    def heuristic(a, b):
        (x1, y1), (x2, y2) = a, b
        return abs(x1 - x2) + abs(y1 - y2) #math.sqrt((x1 - x2)**2 + (y1 - y2)**2) #

    def legal_directions(self, location, state):
        channels, rows, cols = state.shape
        x, y = location
        directions = [(0, 1), (0, -1), (-1, 0), (1, 0)]  # Down, Up, Left, Right
        legal_d = []
        for dx, dy in directions:
            nx, ny = x + dx, y + dy
            if 0 <= nx < rows  and 0 <= ny < cols and not state[1, nx, ny]:
                legal_d.append((nx, ny))
        return legal_d

    def find_all_pellets(self, state):
        # Find the indices of all ones
        rows, cols = np.where(state[0] == 1)

        # Create a list of tuples for the coordinates
        coordinates = list(zip(rows, cols))
        return coordinates

    def a_star(self, start, goal, state):
        open_set = []
        heapq.heappush(open_set, (0, start))
        came_from = {}
        g_score = {start: 0}
        f_score = {start: self.heuristic(start, goal)}
        closed_set = set()

        while open_set:
            current = heapq.heappop(open_set)[1]
            if current == goal:
                path = []
                while current in came_from:
                    path.append(current)
                    current = came_from[current]
                return path[::-1]  # Reversed path
            
            closed_set.add(current)

            for neighbor in self.legal_directions(current, state):
                if neighbor in closed_set:
                    continue
                
                tentative_g_score = g_score[current] + 1  # Assuming each step costs 1
                if neighbor not in g_score or tentative_g_score < g_score[neighbor]:
                    came_from[neighbor] = current
                    g_score[neighbor] = tentative_g_score
                    f_score[neighbor] = tentative_g_score + self.heuristic(neighbor, goal)
                    heapq.heappush(open_set, (f_score[neighbor], neighbor))

        return None  # Return None if no path is found


    def find_nearest_pellet(self, start, grid):
        pellets = self.find_all_pellets(grid)
        nearest_pellet = None
        shortest_path_length = float('inf')
        shortest_path = []

        for pellet in pellets:
            path = self.a_star(start, pellet, grid)
            if path and len(path) < shortest_path_length:
                shortest_path_length = len(path)
                nearest_pellet = pellet
                shortest_path = path
        return nearest_pellet, shortest_path

    def get_next_coordinate(self, grid, location):
        nearest_pellet, shortest_path = self.find_nearest_pellet(location, grid)
        if nearest_pellet is None:
            print("error")
            return None
        if shortest_path:
            # Get the current location
            current_x, current_y = location
            # Get the next step on the path
            next_x, next_y = shortest_path[0]
            # Calculate the move direction
            move_x, move_y = next_x - current_x, next_y - current_y
            for action, direction in self.actions.items():
                if direction == (move_x, move_y):
                    return action
            
        
        return None

