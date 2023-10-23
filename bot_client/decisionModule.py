import asyncio
from typing import Optional, List

from algo import calc_heuristic, Node
import heapq
from util import location_to_direction

from gameState import GameState, Location, Direction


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

        # If we are currently getting the next move
        self.getting_next_move: bool = False

    # TODO: Consider chase vs scatter mode.
    def _get_target(self) -> Optional[Location]:
        return self.state.find_closest_pellet(self.state.pacmanLoc)
    
    """defining algorithm to find next best move"""
    def algo(self, target: Location) -> List[Location]:
        start = self.state.pacmanLoc #defines current pacman location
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
            if curr.position.at(target.row, target.col):
                path: List[Location] = []
                # Reconstruct the path by following parent pointers
                while curr.position != start:
                    path.append(curr.position)
                    curr = curr.parent

                path.reverse()
                return path

            # Needs to be made serializable
            closed_set.add(curr.position)

            all_neighbors = map(
                lambda dir: (curr.position.row + dir[0], curr.position.col + dir[1]),
                [
                    (1, 0),
                    (-1, 0),
                    (0, 1),
                    (0, -1),
                ],
            )

            valid_neighbors = filter(
                lambda pos: not self.state.wallAt(pos[0], pos[1]),
                all_neighbors,
            )

            for neighbor in valid_neighbors:
                if neighbor in closed_set:
                    continue

                loc = Location()
                loc.update((neighbor[0] << 8) | neighbor[1])
                node = Node(loc, curr)
                node.g = curr.g + 1
                node.h = calc_heuristic(loc, target)
                node.f = node.g + node.h

                heapq.heappush(open_list, node)

        return None
    
    def _get_next_move(self) -> Optional[Direction]:
        self.getting_next_move = True
        target = self._get_target()

        path = self.algo(target)
        if path is not None and len(path) > 0:
            move = location_to_direction(self.state.pacmanLoc, path[0])
            self.getting_next_move = False
            return move

        raise Exception("No path found")
    
    
    async def decision_loop(self) -> str:
        """
        Decision loop for Pacbot
        """

        # Receive values as long as we have access
        # WARNING: 'await' statements should be routinely placed
        # to free the event loop to receive messages, or the
        # client may fall behind on updating the game state!

        await asyncio.sleep(0.2)

        # Lock the game state
        self.state.lock()

        await asyncio.sleep(0.2)
        next_move = self._get_next_move()

        # Unlock the game state
        self.state.unlock()

        if next_move is None:
            print("No move found 🤔")
            await asyncio.sleep(0.2)
        else:
            return ["w", "a", "s", "d"][next_move]
