from typing import Union, List
import math
from algo import algo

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
            next_grid = path[0]
            self.getting_next_move = False
            return next_grid

        raise Exception("No path found")

    # TODO: This does not consider chase vs scatter mode.
    def get_target(self):
        self.current_target = self.state.find_closest_pellet(self.state.pacmanLoc)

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
