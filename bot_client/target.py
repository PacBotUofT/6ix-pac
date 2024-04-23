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
        self.frightened_ghosts = None
        self.normal_ghosts = None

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
            if self.state.numPellets() > 210 or self.state.numPellets() < 20:
                return None
            # if fruit is available: go for it - add is_fruit_av? -> if distance to it is less than fright steps.
            elif self.isFruitAvailable() is True and self.state.pacmanLoc.distance_to(self.state.fruitLoc) <= self.state.fruitSteps:
                return self.state.fruitLoc
            # any other scenario, deal normally as you would.
            else:
                # check if there is a frightened ghost.
                self.frightened_ghosts = self.get_frightened_ghosts()
                # if frightened ghost exists, find the closest one.
                if len(self.frightened_ghosts) > 0:
                    closest_ghost = self.get_closest_ghost(self.frightened_ghosts)
                    # changed from 15 to 12 - can change back if needed.
                    if self.state.pacmanLoc.distance_to(closest_ghost.location) > closest_ghost.frightSteps * 0.9:
                        return None
                    return closest_ghost.location

                # else, check the mode of the game and see what is next.
                # if there are super pellets, go for either the closest or the furthest depending on the mode.
                # if there are no super pellets, go for the closest pellet.

                else:
                    num_super_pellets = self.get_super_pellet_num()
                    # if super pellets exist, check for chase and scatter mode and approach super pellet accordingly.
                    if num_super_pellets > 0:
                        self.normal_ghosts = self.get_normal_ghosts()
                        closest_ghost = self.get_closest_ghost(self.normal_ghosts)
                        if self.state.gameMode == GameModes.CHASE and closest_ghost.location.distance_to(self.state.pacmanLoc) < 10:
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
            if self.state.pelletAt(iterable.row, iterable.col):
                count += 1
        return count
    
    def get_frightened_ghosts(self) -> List[Ghost]:
        """
        Get the frightened ghosts in the game
        """
        return [g for g in self.state.ghosts if g.isFrightened()]
    
    def get_normal_ghosts(self) -> List[Ghost]:
        """
        Get the normal ghosts in the game
        """
        return [g for g in self.state.ghosts if not g.isFrightened()]
    
    def isFruitAvailable(self) -> bool:
        """
        Check if the fruit is available in the game
        """

        return self.state.fruitAt(FRUIT_ROW, FRUIT_COL)
    
    def get_available_super_pellets(self) -> List[Location]:
        """
        Get the available super pellets in the game
        """
        return [point for point in self.super_pellets if self.state.pelletAt(point.row, point.col)]

    def get_closest_super_pellet(self) -> Location:
        """
        Get the closest super pellet to the current location of Pacman
        """
        try:
            x = 0
            y = 0

            # IGNORE FOR NOW
            # if any ghost is within 4 units go for nearest super pellet.
            # if any(self.state.pacmanLoc.distance_to(g.location) < 4 for g in self.state.ghosts):

            available_super_pellets = self.get_available_super_pellets()

            closest_super_pellet = min(
                available_super_pellets,
                key=lambda point: self.state.pacmanLoc.distance_to(point),
            )
            # IGNORE FOR NOW
            # else go for the nearest hiding spot.
            # else:
            #     x, y = min(self.hiding_spots, key=lambda point: self.state.pacmanLoc.distance_to(point))
            return closest_super_pellet

        except Exception as e:
            print(f"Error in _find_closest_super_pellet: {e}")
            return None

    def get_closest_ghost(self, ghosts: List[Ghost]) -> Ghost:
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