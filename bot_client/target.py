from typing import List, Tuple
from gameState import GameState, Location, GameModes, Ghost

DISTANCE_THRESHOLD = 5
AVAILABLE = 1
UNAVAILABLE = 0
EATEN = -1

FRUIT_ROW = 17
FRUIT_COL = 13


SUPER_PELLET_POSITIONS: List[Tuple[int, int]] = [(3, 1), (3, 26), (23, 1), (23, 26)]
HIDING_POSITIONS:       List[Tuple[int, int]] = [(1, 1), (1, 26), (20, 1), (20, 26), (23, 13), (23, 24)]


class TargetSelector:
    def __init__(self, state: GameState) -> None:
        """
        Construct a new decision module object
        """
        self.state = state
        # Game state object to store the game information
        self.location = None
        self.super_pellets = self.init_super_pellets()
        self.hiding_spots = self.init_hiding_spots()

    def init_hiding_spots(self) -> List[Location]:
        hiding_spots: List[Location] = []
        for iterator in HIDING_POSITIONS:
            loc = Location(self.state)
            loc.update((iterator[0] << 8) | iterator[1])
            hiding_spots.append(loc)
        return hiding_spots

    def init_super_pellets(self) -> List[Location]:
        super_pellets: List[Location] = []
        for iterator in SUPER_PELLET_POSITIONS:
            loc = Location(self.state)
            loc.update((iterator[0] << 8) | iterator[1])
            super_pellets.append(loc)
        return super_pellets


    def decide_target_location(self) -> Location:
        """
        Decide the target location for the pacman
        """
        try:
            # if fruit is not available, for first stage sweep pellets
            if self.state.numPellets() > 210:
                return None
            # if fruit is available: go for it - add is_fruit_av? -> if distance to it is less than fright steps.
            elif self.isFruitAvailable() is True and self.state.pacmanLoc.distance_to(self.state.fruitLoc) <= self.state.fruitSteps:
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
                    # changed from 15 to 12 - can change back if needed.
                    if self.state.pacmanLoc.distance_to(loc_to_return) > 12 :
                        return None
                    return loc_to_return

                # else, check the mode of the game and see what is next.
                # if there are super pellets, go for either the closest or the furthest depending on the mode.
                # if there are no super pellets, go for the closest pellet.

                else:
                    num_super_pellets = self.get_super_pellet_num()
                    # if super pellets exist, check for chase and scatter mode and approach super pellet accordingly.
                    if num_super_pellets > 0:
                        if self.state.gameMode == GameModes.CHASE:
                            return self.get_closest_super_pellet()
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
        for iterable in self.super_pellets:
            if self.state.pelletAt(iterable.x, iterable.y):
                count += 1
        return count
    
    def isFruitAvailable(self) -> bool:
        """
        Check if the fruit is available in the game
        """

        return self.state.fruitAt(FRUIT_ROW, FRUIT_COL)

    def get_closest_super_pellet(self) -> Location:
        """
        Get the closest super pellet to the current location of Pacman
        """

        # bait ghosts from this function. if ghosts are within 4 units, then proceed with the power pellet.
        # otherwise, stall at a point. 
        try:

            x = 0
            y = 0

            # IGNORE FOR NOW
            # if any ghost is within 4 units go for nearest super pellet.
            # if any(self.state.pacmanLoc.distance_to(g.location) < 4 for g in self.state.ghosts):
            x, y = min(
                filter(lambda point: self.state.pelletAt(point.row, point.col), self.super_pellets),
                key=lambda point: self.state.pacmanLoc.distance_to_overload(point),
            )
            # IGNORE FOR NOW
            # else go for the nearest hiding spot.
            # else:
            #     x, y = min(self.hiding_spots, key=lambda point: self.state.pacmanLoc.distance_to(point))

            closest_super_pellet = Location(self.state)
            closest_super_pellet.update((x << 8) | y)
            return closest_super_pellet

        except Exception as e:
            print(f"Error in _find_closest_super_pellet: {e}")
            return self._get_away_from_ghosts_when_cant_find_pellets()

    def get_furthest_super_pellet(self) -> Location:
        """
        Get the closest super pellet to the current location of Pacman
        """
        try:
            x, y = max(
                filter(lambda point: self.state.pelletAt(point.row, point.col), self.super_pellets),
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
