from typing import List, Tuple
from gameState import GameState, Location, GameModes, Ghost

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

    def decide_target_location(self) -> Location:
        """
        Decide the target location for the pacman
        """
        try:
            # if fruit is not available, for first stage sweep pellets
            if self.state.numPellets() > 210:
                return None
            # the moment first fruit is available, go for it until you eat it.
            elif self.state.numPellets() <= 174 and self.state.fruitAt(FRUIT_ROW, FRUIT_COL) == True and self.state.pacmanLoc.distance_to(self.state.fruitLoc) <= 30: 
                return self.state.fruitLoc
            # any other scenario, deal normally as you would.
            else:
                # check if there is a frightened ghost.
                frightened_ghosts = [
                    g.location for g in self.state.ghosts if g.isFrightened()
                ]
                # if frightened ghost exists, find the closest one.
                if len(frightened_ghosts) > 0:
                    loc_to_return = self.get_closest_frightened_ghost(frightened_ghosts)
                    if self.state.pacmanLoc.distance_to(loc_to_return) > 15 :
                        return None
                    return loc_to_return

                # else, check the mode of the game and see what is next.
                # if there are super pellets, go for either the closest or the furthest depending on the mode.
                # if there are no super pellets, go for the closest pellet.

                else:
                    num_super_pellets, super_pellets = self.get_super_pellet_num()
                    # if super pellets exist, check for chase and scatter mode and approach super pellet accordingly.
                    if num_super_pellets > 0:
                        # is second cherry available? if so, go for it within the window
                        if self.state.fruitAt(FRUIT_ROW, FRUIT_COL) == True and self.state.numPellets() <=74 and self.state.pacmanLoc.distance_to(self.state.fruitLoc) <= 30:
                            return self.state.fruitLoc
                        else:
                            if self.state.gameMode == GameModes.CHASE:
                                return self.get_closest_super_pellet(super_pellets)
                            elif self.state.gameMode == GameModes.SCATTER:
                                return None
                    else:
                        return None

        except Exception as e:
            print(f"Error in finding closest pellet: {e}")
            return None

    def get_super_pellet_num(self):
        """
        Get the number of super pellets in the game
        """
        count = 0
        super_pellet_pos = []
        for iterable in SUPER_PELLET_POSITIONS:
            if self.state.pelletAt(iterable[0], iterable[1]):
                count += 1
                super_pellet_pos.append(iterable)
        return count, super_pellet_pos

    def get_closest_super_pellet(
        self, super_pellets: List[Tuple[int, int]]
    ) -> Location:
        """
        Get the closest super pellet to the current location of Pacman
        """
        try:
            x, y = min(
                super_pellets,
                key=lambda point: self.state.pacmanLoc.distance_to_overload(point),
            )

            closest_super_pellet = Location(self.state)
            closest_super_pellet.update((x << 8) | y)
            return closest_super_pellet

        except Exception as e:
            print(f"Error in _find_closest_super_pellet: {e}")
            return self._get_away_from_ghosts_when_cant_find_pellets()

    def get_furthest_super_pellet(
        self, super_pellets: List[Tuple[int, int]]
    ) -> Location:
        """
        Get the closest super pellet to the current location of Pacman
        """
        try:
            x, y = max(
                super_pellets,
                key=lambda point: self.state.pacmanLoc.distance_to_overload(point),
            )

            furthest_super_pellet = Location(self.state)
            furthest_super_pellet.update((x << 8) | y)
            return furthest_super_pellet

        except Exception as e:
            print(f"Error in _find_furthest_super_pellet: {e}")
            return self._get_away_from_ghosts_when_cant_find_pellets()

    def get_closest_frightened_ghost(self, frightened_ghosts: List[Ghost]) -> Location:
        """
        Get the closest frightened ghost to the current location of Pacman
        """
        return min(
            frightened_ghosts, key=lambda ghost: self.state.pacmanLoc.distance_to(ghost)
        )
