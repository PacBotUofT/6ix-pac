from typing import List, Tuple
from gameState import GameState, Location, GameModes, Ghost
import traceback

DISTANCE_THRESHOLD = 5
AVAILABLE = 1
UNAVAILABLE = 0
EATEN = -1

FRUIT_ROW = 17
FRUIT_COL = 13


SUPER_PELLET_POSITIONS: List[Tuple[int, int]] = [(3, 1), (3, 26), (23, 1), (23, 26)]


class TargetSelector:
    def __init__(self, state: GameState) -> None:
        """
        Construct a new decision module object
        """
        self.state = state
        # Game state object to store the game information
        self.location = None

        self.init_super_pellets()

    def init_super_pellets(self) -> List[Location]:
        self.super_pellets: List[Location] = []
        for iterator in SUPER_PELLET_POSITIONS:
            loc = Location(self.state)
            loc.update((iterator[0] << 8) | iterator[1])
            self.super_pellets.append(loc)

    def decide_target_location(self) -> Location:
        """
        Decide the target location for the pacman
        """
        try:
            num_pellets = self.state.numPellets()
            # if fruit is not available, for first stage sweep pellets
            if num_pellets > 210 or num_pellets < 25:
                return None
            # if fruit is available: go for it - add is_fruit_av? -> if distance to it is less than fright steps.
            elif (
                self.isFruitAvailable()
                and self.state.pacmanLoc.distance_to(self.state.fruitLoc)
                <= self.state.fruitSteps
            ):
                return self.state.fruitLoc
            # any other scenario, deal normally as you would.
            else:
                # check if there is a frightened ghost.
                frightened_ghosts = list(self.get_frightened_ghosts())
                if (frightened_ghosts):
                    closest_ghost = self.get_closest_ghost(frightened_ghosts)
                    # print("Closest ghost:", closest_ghost.color)
                    if (
                        self.state.pacmanLoc.distance_to(closest_ghost.location)
                        > closest_ghost.frightSteps * 0.8
                    ):
                        return None
                    return closest_ghost.location
                # except ValueError as v:
                #     print(f"Error in finding closest ghost: {v}")
                else:
                    if self.state.gameMode == GameModes.CHASE:
                        normal_ghosts = list(self.get_normal_ghosts())
                        if(normal_ghosts):
                            closest_ghost = self.get_closest_ghost(normal_ghosts)
                            if closest_ghost.location.distance_to(self.state.pacmanLoc) < 6:
                                return self.get_closest_super_pellet()
                        else:
                            return None
                    elif self.state.gameMode == GameModes.SCATTER:
                        return None
                # except Exception as e:
                #     print(f"Except-all: {e}")
                    # return None

        except Exception as e:
            print(f"Error in deciding target location: {e}")
            traceback.print_exc()
            return None

    def get_frightened_ghosts(self):
        """
        Get the frightened ghosts in the game
        """
        return filter(lambda g: g.isFrightened(), self.state.ghosts)

    def get_normal_ghosts(self):
        """
        Get the normal ghosts in the game
        """
        return filter(lambda g: not g.isFrightened(), self.state.ghosts)

    def isFruitAvailable(self) -> bool:
        """
        Check if the fruit is available in the game
        """

        return self.state.fruitAt(FRUIT_ROW, FRUIT_COL)

    def get_available_super_pellets(self):
        """
        Get the available super pellets in the game
        """
        return filter(
            lambda sp: self.state.pelletAt(sp.row, sp.col), self.super_pellets
        )

    def get_closest_super_pellet(self) -> Location:
        """
        Get the closest super pellet to the current location of Pacman
        """
        try:

            available_super_pellets = list(self.get_available_super_pellets())
            if(available_super_pellets):
                closest_super_pellet = min(
                    available_super_pellets,
                    key=lambda point: self.state.pacmanLoc.distance_to(point),
                )

                return closest_super_pellet
            else:
                return None

        except Exception as e:
            print(f"Error in _find_closest_super_pellet: {e}")
            return None

    def get_closest_ghost(self, ghosts) -> Ghost:
        """
        Get the closest frightened ghost to the current location of Pacman
        """

        return min(
            ghosts, key=lambda ghost: self.state.pacmanLoc.distance_to(ghost.location)
        )


# need this function for reference.
# def get_furthest_super_pellet(self) -> Location:
#     """
#     Get the closest super pellet to the current location of Pacman
#     """
#     try:

#         available_super_pellets = self.get_available_super_pellets()
#         furthest_super_pellet = max(
#             available_super_pellets,
#             key=lambda point: self.state.pacmanLoc.distance_to(point),
#         )
#         return furthest_super_pellet

#     except Exception as e:
#         print(f"Error in _find_furthest_super_pellet: {e}")
#         return None
