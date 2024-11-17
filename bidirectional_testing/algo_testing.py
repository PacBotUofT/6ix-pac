from grid import grid
from constants import I, o, e, n
import heapq
import time
import math
import random
import csv

def heuristic(a, b):
    """Heuristic function for A*."""
    return math.hypot(b[0] - a[0], b[1] - a[1]) 
    # return 0 #djikstra
    # return abs(b[0] - a[0]) + abs(b[1] - a[1]) #manhattan
    

def get_neighbors(node, grid):
    """Get valid neighboring cells (up, down, left, right)."""
    x, y = node
    neighbors = []
    directions = [(-1,0), (1,0), (0,-1), (0,1)]
    for dx, dy in directions:
        nx, ny = x + dx, y + dy
        if 0 <= ny < len(grid) and 0 <= nx < len(grid[0]):
            cell = grid[ny][nx]
            if cell != I:
                neighbors.append((nx, ny))
    return neighbors

def reconstruct_path(came_from, current):
    """Reconstructs the path from start to goal."""
    total_path = [current]
    while current in came_from:
        current = came_from[current]
        total_path.append(current)
    total_path.reverse()
    return total_path

def astar(start, goal, grid):
    """A* algorithm implementation."""
    open_set = []
    heapq.heappush(open_set, (0, start))
    came_from = {}
    g_score = {start: 0}
    f_score = {start: heuristic(start, goal)}
    closed_set = set()

    while open_set:
        current_f, current = heapq.heappop(open_set)
        if current == goal:
            return reconstruct_path(came_from, current)
        closed_set.add(current)
        for neighbor in get_neighbors(current, grid):
            if neighbor in closed_set:
                continue
            tentative_g_score = g_score[current] + 1
            if neighbor not in g_score or tentative_g_score < g_score[neighbor]:
                came_from[neighbor] = current
                g_score[neighbor] = tentative_g_score
                f_score[neighbor] = tentative_g_score + heuristic(neighbor, goal)
                heapq.heappush(open_set, (f_score[neighbor], neighbor))
    return None

def bidirectional_astar(start, goal, grid):
    """Bidirectional A* algorithm implementation."""
    open_set_start = []
    heapq.heappush(open_set_start, (0, start))
    came_from_start = {}
    g_score_start = {start: 0}
    f_score_start = {start: heuristic(start, goal)}

    open_set_goal = []
    heapq.heappush(open_set_goal, (0, goal))
    came_from_goal = {}
    g_score_goal = {goal: 0}
    f_score_goal = {goal: heuristic(goal, start)}

    closed_set_start = set()
    closed_set_goal = set()

    meeting_node = None

    while open_set_start and open_set_goal:
        # Expand from start
        current_f_start, current_start = heapq.heappop(open_set_start)
        closed_set_start.add(current_start)
        if current_start in closed_set_goal:
            meeting_node = current_start
            break
        for neighbor in get_neighbors(current_start, grid):
            if neighbor in closed_set_start:
                continue
            tentative_g_score = g_score_start[current_start] + 1
            if neighbor not in g_score_start or tentative_g_score < g_score_start[neighbor]:
                came_from_start[neighbor] = current_start
                g_score_start[neighbor] = tentative_g_score
                f_score_start[neighbor] = tentative_g_score + heuristic(neighbor, goal)
                heapq.heappush(open_set_start, (f_score_start[neighbor], neighbor))

        # Expand from goal
        current_f_goal, current_goal = heapq.heappop(open_set_goal)
        closed_set_goal.add(current_goal)
        if current_goal in closed_set_start:
            meeting_node = current_goal
            break
        for neighbor in get_neighbors(current_goal, grid):
            if neighbor in closed_set_goal:
                continue
            tentative_g_score = g_score_goal[current_goal] + 1
            if neighbor not in g_score_goal or tentative_g_score < g_score_goal[neighbor]:
                came_from_goal[neighbor] = current_goal
                g_score_goal[neighbor] = tentative_g_score
                f_score_goal[neighbor] = tentative_g_score + heuristic(neighbor, start)
                heapq.heappush(open_set_goal, (f_score_goal[neighbor], neighbor))

        # Check for meeting point
        common_nodes = closed_set_start.intersection(closed_set_goal)
        if common_nodes:
            meeting_node = common_nodes.pop()
            break

    if meeting_node is None:
        return None

    # Reconstruct path
    path_from_start = reconstruct_path(came_from_start, meeting_node)
    path_from_goal = reconstruct_path(came_from_goal, meeting_node)
    path_from_goal.reverse()
    total_path = path_from_start[:-1] + path_from_goal
    return total_path

def main():
    # Collect all valid positions
    valid_positions = []
    for y in range(len(grid)):
        for x in range(len(grid[0])):
            if grid[y][x] == o:
                valid_positions.append((x, y))

    num_tests = 1000  # Number of test cases

    # Open the CSV file
    with open('path_comparison.csv', 'w', newline='') as csvfile:
        fieldnames = ['Start_X', 'Start_Y', 'Goal_X', 'Goal_Y', 'A*_Path_Length', 'Bidirectional_A*_Path_Length', 'Paths_Same', 'Path_Lengths_Same', 'Time_A*_ns', 'Time_Bidirectional_A*_ns']
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()

        for _ in range(num_tests):
            # Randomly select start and goal positions
            start = random.choice(valid_positions)
            goal = random.choice(valid_positions)
            while goal == start:
                goal = random.choice(valid_positions)
            
            # Run A* algorithm
            start_time = time.perf_counter_ns()
            path_astar = astar(start, goal, grid)
            end_time = time.perf_counter_ns()
            time_astar = end_time - start_time
            path_astar_length = len(path_astar) if path_astar else None

            # Run Bidirectional A* algorithm
            start_time = time.perf_counter_ns()
            path_bidirectional = bidirectional_astar(start, goal, grid)
            end_time = time.perf_counter_ns()
            time_bidirectional = end_time - start_time
            path_bidirectional_length = len(path_bidirectional) if path_bidirectional else None

            # Compare paths
            paths_same = (path_astar == path_bidirectional)
            path_lengths_same = (path_astar_length == path_bidirectional_length)

            # If paths are not same or path lengths are not same, write to file
            if not paths_same or not path_lengths_same:
                writer.writerow({
                    'Start_X': start[0],
                    'Start_Y': start[1],
                    'Goal_X': goal[0],
                    'Goal_Y': goal[1],
                    'A*_Path_Length': path_astar_length,
                    'Bidirectional_A*_Path_Length': path_bidirectional_length,
                    'Paths_Same': paths_same,
                    'Path_Lengths_Same': path_lengths_same,
                    'Time_A*_ns': time_astar,
                    'Time_Bidirectional_A*_ns': time_bidirectional
                })

if __name__ == "__main__":
    main()

