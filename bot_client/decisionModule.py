# Asyncio (for concurrency)
import asyncio
from typing import Union
import math

# Game state
from gameState import GameState, Location


class DecisionModule:
    """
    Sample implementation of a decision module for high-level
    programming for Pacbot, using asyncio.
    """

    def __init__(self, state: GameState) -> None:
        """
        Construct a new decision module object
        """

        # Game state object to store the game information
        self.state = state

        # Where the pacman is currently heading to
        self.current_target: Union[Location, None] = None

    # TODO: Implement this
    def _should_skip_getting_move(self):
        # Previously we were skipping if:
        # The game is not initialized
        # We are already getting a move
        # The game is paused
        pass

    # Temporary function to organize bits of some code
    def stuff(self):
        self._are_frightened = any(ghost.is_scared() for ghost in self.state.ghosts)

        if self.pacman == self._current_target:
            self._current_target = None

    # TODO: Following is the old code. Re-implement this
    def _get_next_move(self):
        pass
        next_grid, direction = None, NextMove.STOP
        self._getting_next_move = True

        path = algo1(self.grid, self.pacman, self._current_target)
        if path is not None and len(path) > 0:
            next_grid = path[0]
            direction = get_direction_from_next_move(self.pacman, next_grid)

        self._getting_next_move = False
        return next_grid, direction

    # TODO: This does not consider chase vs scatter mode.
    def get_target(self):
        nearest_scared_ghost = self.find_nearest_scared_ghost()
        if nearest_scared_ghost is not None:
            self.current_target = nearest_scared_ghost
            return

        self.current_target = self.grid.find_closest_pellet(self.pacman)

        """
        Re-think the following
        if self._current_target is None:
            self._current_target = self.grid.find_farthest_power_pellet(self.pacman)
        """

    def find_closest_pellet(self, anchor: Location) -> Location:
        num_rows = len(self.state.pelletArr)
        closest_distance: float = math.inf()
        closest_pellet: Location = Location()

        for x in range(num_rows):
            # TODO: Replace 28 with a defined constant
            for y in range(28):
                if self.state.pelletAt(x, y) is True:
                    distance = anchor.distance_to(x, y)
                    if distance < closest_distance:
                        closest_distance = distance
                        closest_pellet.update((x << 8) | y)

        return closest_pellet

    def find_nearest_scared_ghost(self) -> Union[Location, None]:
        ghosts = self.state.ghosts
        scared_ghosts = filter(lambda ghost: ghost.is_frightened(), ghosts)

        if len(scared_ghosts) == 0:
            return None

        return min(
            scared_ghosts, key=lambda ghost: self.pacman.distance_to(ghost.pos)
        ).location

    async def decision_loop(self) -> str:
        """
        Decision loop for Pacbot
        """

        # Receive values as long as we have access
        # WARNING: 'await' statements should be routinely placed
        # to free the event loop to receive messages, or the
        # client may fall behind on updating the game state!

        # Lock the game state
        # self.state.lock()

        # Replace this with the actual decisions for Pacbot
        await asyncio.sleep(1)

        # Currently only moves right
        return "d"

        # Unlock the game state
        # # self.state.unlock()


"""
import heapq
from typing import List
from util import Coordinate, Grid


# Define a class to represent nodes in the grid
class Node:
    def __init__(self, position: Coordinate, parent=None):
        self.position = position
        self.parent = parent
        self.g = 0  # Cost from start node to current node
        self.h = 0  # Heuristic cost (estimated cost to reach goal)
        self.f = 0  # Total cost: g + h

    # heap sorting based on 'f' values
    def __lt__(self, other):
        return self.f < other.f


# Calculate the Manhattan distance heuristic between two positions
#  |x2 - x1| + |y2 - y1|
def calc_heuristic(current: Coordinate, target: Coordinate):
    return current.distance_to(target)


# Find a path from start to target position using A* algorithm
def algo1(grid: Grid, start: Coordinate, target: Coordinate) -> List[Coordinate]:
    open_list: List[Node] = list()  # Priority queue for open nodes
    closed_set = set()  # Set to store visited nodes

    # Create the start node and initialize its costs
    head = Node(start, None)
    head.g = 0
    head.h = calc_heuristic(start, target)
    head.f = head.h

    # Add the start node to open list
    heapq.heappush(open_list, head)

    while open_list:
        curr = heapq.heappop(open_list)
        # Get the node with the lowest f value

        # Check if the current node is the target node
        if curr.position == target:
            path: List[Coordinate] = []
            # Reconstruct the path by following parent pointers
            while curr.position != start:
                path.append(curr.position)
                curr = curr.parent

            path.reverse()
            return path

        closed_set.add(curr.position.as_tuple())

        for neighbor in grid.get_valid_neighbors(curr.position):
            if neighbor.as_tuple() in closed_set:
                continue

            node = Node(neighbor, curr)
            node.g = curr.g + 1
            node.h = calc_heuristic(neighbor, target)
            node.f = node.g + node.h

            heapq.heappush(open_list, node)

    return None
"""
