from typing import List, Tuple
from gameState import GameState, Location, GameModes, Ghost

DISTANCE_THRESHOLD = 5
AVAILABLE = 1
UNAVAILABLE = 0
EATEN = -1


SUPER_PELLET_POSITIONS: List[Tuple[int, int]] = [(3, 1), (3, 26), (23, 1), (23, 26)]


class Target:
    def __init__(self, state: GameState, fruitsAvailable: list[bool]) -> None:
        """
        Construct a new decision module object
        """
        # Game state object to store the game information
        self.location = self.decide_target_location(state, fruitsAvailable)

    def decide_target_location(
        self, state: GameState, fruitsAvailable: list[int]
    ) -> Location:
        """
        Decide the target location for the pacman
        """
        try:
            # if fruit is not available, for first stage sweep pellets
            if fruitsAvailable[0] == UNAVAILABLE and fruitsAvailable[1] == UNAVAILABLE:
                return None
            # the moment first fruit is available, go for it
            elif fruitsAvailable[0] == AVAILABLE:
                return state.fruitLoc
            # any other scenario, deal normally as you would.
            else:
                # check if there is a frightened ghost.
                frightened_ghosts = [
                    g.location for g in state.ghosts if g.isFrightened()
                ]
                # if frightened ghost exists, find the closest one.
                if len(frightened_ghosts) > 0:
                    return self.get_closest_frightened_ghost(state, frightened_ghosts)

                # else, check the mode of the game and see what is next.
                # if there are super pellets, go for either the closest or the furthest depending on the mode.
                # if there are no super pellets, go for the closest pellet.

                else:
                    num_super_pellets, super_pellets = self.get_super_pellet_num(state)
                    # if super pellets exist, check for chase and scatter mode and approach super pellet accordingly.
                    if num_super_pellets > 0:
                        # is second cherry available? if so, go for it.
                        if fruitsAvailable[1] == AVAILABLE:
                            return state.fruitLoc
                        else:
                            if state.mode == GameModes.CHASE:
                                return self.get_closest_super_pellet(
                                    state, super_pellets
                                )
                            elif state.mode == GameModes.SCATTER:
                                return self.get_furthest_super_pellet(
                                    state, super_pellets
                                )
                    else:
                        return None

        except:
            print("Error in finding closest pellet")
            # either target \

    def get_super_pellet_num(self, state: GameState):
        """
        Get the number of super pellets in the game
        """
        count = 0
        super_pellet_pos = []
        for iterable in SUPER_PELLET_POSITIONS:
            if state.pelletAt(iterable[0], iterable[1]):
                count += 1
                super_pellet_pos.append(iterable)
        return count, super_pellet_pos

    def get_closest_super_pellet(
        self, state: GameState, super_pellets: List[Tuple[int, int]]
    ) -> Location:
        """
        Get the closest super pellet to the current location of Pacman
        """
        try:
            x, y = min(
                super_pellets,
                key=lambda point: state.pacmanLoc.distance_to_overload(point),
            )

            closest_super_pellet = Location(state)
            closest_super_pellet.update((x << 8) | y)
            return closest_super_pellet

        except Exception as e:
            print(f"Error in _find_closest_super_pellet: {e}")
            return self._get_away_from_ghosts_when_cant_find_pellets()

    def get_furthest_super_pellet(
        self, state: GameState, super_pellets: List[Tuple[int, int]]
    ) -> Location:
        """
        Get the closest super pellet to the current location of Pacman
        """
        try:
            x, y = max(
                super_pellets,
                key=lambda point: state.pacmanLoc.distance_to_overload(point),
            )

            furthest_super_pellet = Location(state)
            furthest_super_pellet.update((x << 8) | y)
            return furthest_super_pellet

        except Exception as e:
            print(f"Error in _find_furthest_super_pellet: {e}")
            return self._get_away_from_ghosts_when_cant_find_pellets()

    def get_closest_frightened_ghost(
        state: GameState, frightened_ghosts: List[Ghost]
    ) -> Location:
        """
        Get the closest frightened ghost to the current location of Pacman
        """
        return min(
            frightened_ghosts, key=lambda ghost: state.pacmanLoc.distance_to(ghost)
        )
