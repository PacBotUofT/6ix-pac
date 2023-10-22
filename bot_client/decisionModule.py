from typing import Union, List
import math
from algo import algo
from collections import deque

# Asyncio (for concurrency)
import asyncio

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

        # If we are currently getting the next move
        self.getting_next_move: bool = False

    # TODO: Following is the old code. Re-implement this
    def _get_next_move(self):
        self.getting_next_move = True

        path = algo(self.state, self.state.pacmanLoc, self.current_target)
        if path is not None and len(path) > 0:
            # for stuff in path:
            #     print(stuff.row, stuff.col)
            next_grid = path[0]
            self.getting_next_move = False
            return next_grid

        raise Exception("No path found")

    # TODO: This does not consider chase vs scatter mode.
    def get_target(self):
        # nearest_scared_ghost = self.find_nearest_scared_ghost()
        # if nearest_scared_ghost is not None:
        #     self.current_target = nearest_scared_ghost
        #     return

        print("Pacman:", self.state.pacmanLoc.row, self.state.pacmanLoc.col)
        self.current_target = self.find_closest_pellet(self.state.pacmanLoc)
        print("Current target", self.current_target.row, self.current_target.col)

        """
        Re-think the following
        if self._current_target is None:
            self._current_target = self.grid.find_farthest_power_pellet(self.pacman)
        """

    def find_closest_pellet(self, anchor: Location) -> Location:
        print("ANCHOR", anchor)
        queue = deque([(anchor.row, anchor.col)])
        visited = set([anchor])

        while queue:
            pos = queue.popleft()
            row, col = pos

            if self.state.pelletAt(row, col) is True:
                loc = Location()
                loc.update((row << 8) | col)
                print("LOCATION", loc.row, loc.col)
                return loc

            for dr, dc in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
                new_row, new_col = row + dr, col + dc

                if (
                    0 <= new_row < 31
                    and 0 <= new_col < 28
                    and self.state.wallAt(new_row, new_col) is False
                    and (new_row, new_col) not in visited
                ):
                    queue.append((new_row, new_col))
                    visited.add((new_row, new_col))

        raise Exception("No pellet found")

    def find_nearest_scared_ghost(self) -> Union[Location, None]:
        ghosts = self.state.ghosts
        scared_ghosts = list(filter(lambda ghost: ghost.is_frightened(), ghosts))

        if len(scared_ghosts) == 0:
            return None

        return min(
            scared_ghosts,
            key=lambda ghost: self.state.pacmanLoc.distance_to(
                ghost.location.row, ghost.location.col
            ),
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

        # print(self.state.pacmanLoc.row, self.state.pacmanLoc.col)
        self.get_target()
        # print(self.current_target.row, self.current_target.col)
        next_move = self._get_next_move()
        # print(next_move.row, next_move.col)

        p_loc = self.state.pacmanLoc

        try:
            if p_loc.row == next_move.row:
                if p_loc.col < next_move.col:
                    return "d"
                else:
                    return "a"
            else:
                if p_loc.row < next_move.row:
                    return "s"
                else:
                    return "w"
        except:  # noqa: E722
            print("WHOOOOOPS")
            return ""

        # Currently only moves right
        return "d"

        # Unlock the game state
        # # self.state.unlock()
