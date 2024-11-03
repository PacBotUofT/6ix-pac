import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import numpy as np
import heapq
import time
import math
from grid import grid

# Convert grid to numeric array
grid_array = np.zeros((len(grid), len(grid[0])), dtype=int)

for y in range(len(grid)):
    for x in range(len(grid[0])):
        cell = grid[y][x]
        if cell == 1:
            grid_array[y][x] = 0  # Wall
        elif cell == 2 or cell == 3:
            grid_array[y][x] = 1  
        elif cell == 5:
            grid_array[y][x] = 1  
        else:
            grid_array[y][x] = 1  # Default to open space

# Define the color map
cmap = mcolors.ListedColormap([
    'black',     # 0: Wall
    'white',     # 1: Open space
    'yellow',    # 2: Special node (not used in this code)
    'lightblue', # 3: Explored from start
    'green',     # 4: Frontier from start
    'red',       # 5: Start node
    'orange',    # 6: Goal node
    'purple',    # 7: Path
    'pink',      # 8: Explored from goal
    'lightgreen' # 9: Frontier from goal
])

def heuristic(a, b):
    """Heuristic function for A* (Manhattan distance)."""
    (x1, y1) = a
    (x2, y2) = b
    return math.sqrt((x1 - x2)**2 + (y1 - y2)**2) #abs(x1 - x2) + abs(y1 - y2) #

def get_neighbors(node, grid):
    """Get valid neighboring cells (up, down, left, right)."""
    x, y = node
    neighbors = []
    directions = [(-1,0), (1,0), (0,-1), (0,1)]
    for dx, dy in directions:
        nx, ny = x + dx, y + dy
        if 0 <= ny < len(grid) and 0 <= nx < len(grid[0]):
            cell = grid[ny][nx]
            if cell != 1:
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

def astar(start, goal, grid, grid_array, im, ax):
    """A* algorithm implementation with visualization."""
    open_set = []
    heapq.heappush(open_set, (0, start))
    came_from = {}
    g_score = {start: 0}
    f_score = {start: heuristic(start, goal)}
    closed_set = set()

    while open_set:
        current_f, current = heapq.heappop(open_set)
        
        if current == goal:
            # Reconstruct path and visualize
            path = reconstruct_path(came_from, current)
            for node in path:
                if node != start and node != goal:
                    grid_array[node[1]][node[0]] = 7  # Path node
            im.set_data(grid_array)
            plt.draw()
            plt.pause(0.1)
            return path

        closed_set.add(current)
        if current != start and current != goal:
            grid_array[current[1]][current[0]] = 3  # Explored node

        for neighbor in get_neighbors(current, grid):
            if neighbor in closed_set:
                continue
            tentative_g_score = g_score[current] + 1
            if neighbor not in g_score or tentative_g_score < g_score[neighbor]:
                came_from[neighbor] = current
                g_score[neighbor] = tentative_g_score
                f_score[neighbor] = tentative_g_score + heuristic(neighbor, goal)
                heapq.heappush(open_set, (f_score[neighbor], neighbor))
                if neighbor != start and neighbor != goal:
                    grid_array[neighbor[1]][neighbor[0]] = 4  # Frontier node

        # Update the visualization
        im.set_data(grid_array)
        plt.draw()
        plt.pause(0.01)
    return None

def bidirectional_astar(start, goal, grid, grid_array, im, ax):
    """Bidirectional A* algorithm implementation with visualization."""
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
        if current_start != start and current_start != goal:
            grid_array[current_start[1]][current_start[0]] = 3  # Explored from start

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
                if neighbor != start and neighbor != goal:
                    grid_array[neighbor[1]][neighbor[0]] = 4  # Frontier from start

        # Expand from goal
        current_f_goal, current_goal = heapq.heappop(open_set_goal)
        closed_set_goal.add(current_goal)
        if current_goal != start and current_goal != goal:
            grid_array[current_goal[1]][current_goal[0]] = 8  # Explored from goal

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
                if neighbor != start and neighbor != goal:
                    grid_array[neighbor[1]][neighbor[0]] = 9  # Frontier from goal

        # Update the visualization
        im.set_data(grid_array)
        plt.draw()
        plt.pause(0.01)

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

    # Mark the path in the grid_array
    for node in total_path:
        if node != start and node != goal:
            grid_array[node[1]][node[0]] = 7  # Path node

    # Update the visualization
    im.set_data(grid_array)
    plt.draw()
    plt.pause(0.1)

    return total_path

def main():
    # Copy the grid as defined above
    global grid_array

    starts = [(24,6), (14,7), (28,20), (15,15), (29,23)]
    goals = [(22, 16), (1,1), (21,15)]
    
    
    
    start = starts[2]
    goal = goals[1] 

    # Mark start and goal positions in the grid_array
    grid_array[start[1]][start[0]] = 5  # Start node
    grid_array[goal[1]][goal[0]] = 6    # Goal node

    # Set up the visualization
    fig, ax = plt.subplots()
    im = ax.imshow(grid_array, cmap=cmap)
    plt.show(block=False)
    plt.pause(0.1)

    print("Start position:", start)
    print("Goal position:", goal)

    # Run A* algorithm
    start_time = time.perf_counter_ns()
    path_astar = astar(start, goal, grid, grid_array, im, ax)
    end_time = time.perf_counter_ns()
    print("A* path length:", len(path_astar) if path_astar else None)
    # print("A* took", end_time - start_time, "nanoseconds")
    plt.pause(1)

    # Reset the grid for bidirectional A*
    # Recreate grid_array
    grid_array = np.zeros((len(grid), len(grid[0])), dtype=int)

    for y in range(len(grid)):
        for x in range(len(grid[0])):
            cell = grid[y][x]
            if cell == 1:
                grid_array[y][x] = 0  # Wall
            elif cell == 2 or cell == 3:
                grid_array[y][x] = 1  # Open space
            elif cell == 5:
                grid_array[y][x] = 1  # Open space
            else:
                grid_array[y][x] = 1  # Default to open space

    # Mark start and goal positions in the grid_array
    grid_array[start[1]][start[0]] = 5  # Start node
    grid_array[goal[1]][goal[0]] = 6    # Goal node

    # Update the imshow
    im.set_data(grid_array)
    plt.draw()
    plt.pause(0.1)

    # Run Bidirectional A* algorithm
    start_time = time.perf_counter_ns()
    path_bidirectional = bidirectional_astar(start, goal, grid, grid_array, im, ax)
    end_time = time.perf_counter_ns()
    print("Bidirectional A* path length:", len(path_bidirectional) if path_bidirectional else None)
    # print("Bidirectional A* took", end_time - start_time, "nanoseconds")
    plt.pause(1)

    # Optionally, compare paths
    if path_astar and path_bidirectional:
        if path_astar == path_bidirectional:
            print("Paths are identical.")
        else:
            print("Paths are different.")
    else:
        print("One of the paths was not found.")

    plt.show()

if __name__ == "__main__":
    main()
