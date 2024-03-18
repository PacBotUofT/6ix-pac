import asyncio
import heapq
from typing import List, Tuple
from algo import Node
from heuristic import Heuristic
from util import location_to_direction, direction_to_elec_move, next_move_in_direction
import copy

from gameState import GameState, Directions, Location, GameModes
import sys
import time

measure_time_enabled = "-measure-time" in sys.argv

if "-elec" in sys.argv:
    from motor_control import move_robot

GRID_WIDTH = 31
GRID_HEIGHT = 31
DISTANCE_THRESHOLD = 5
MINMAX_ITERATIONS = 5

ALL_DIRECTIONS = [
    Directions.UP,
    Directions.DOWN,
    Directions.LEFT,
    Directions.RIGHT,
]

SUPER_PELLET_POSITIONS: List[Tuple[int, int]] = [(3, 1), (3, 26), (23, 1), (23, 26)]


class DecisionNode:
    def __init__(self, score: int, loc: Location):
        self.score = score
        self.loc = loc
        self.children = []

    def get_min_score(self) -> int:
        res = float("inf")
        for child in self.children:
            res = min(res, child.score)
        return res

    def add_child(self, node):
        self.children.append(node)

    def minmax_path(self) -> (int, List[Location]):
        if len(self.children) > 0:
            min_score = float("inf")
            path = None
            for child in self.children:
                (min_score_cndt, path_cndt) = child.minmax_path()
                if min_score_cndt < min_score:
                    min_score = min_score_cndt
                    path = path_cndt

            if path:
                path.append(self.loc)
            return (min_score, path)
        else:
            return (self.score, [self.loc])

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
        self.heuristic = Heuristic(state)
        self.path = []

    # TODO: Consider chase vs scatter mode.
    def _get_target(self) -> Location:
        try:
            return self._find_closest_safe_pellet()
        except Exception as e:
            print(f"Error in finding closest pellet: {e}")
            return self.state.pacmanLoc

    def _is_pellet_safe(
        self, pellet: Location, distance_threshold=DISTANCE_THRESHOLD
    ) -> bool:
        if type(pellet) is not Location:
            pelletLoc = Location(self.state)
            pelletLoc.update((pellet[0] << 8) | pellet[1])
            pellet = pelletLoc

        normal_ghosts = [g for g in self.state.ghosts if not g.isFrightened()]
        return all(
            pellet.distance_to(g.location) > distance_threshold for g in normal_ghosts
        )

    def _find_closest_safe_pellet(self) -> Location:
        """
        Find the closest pellet to the current location of Pacman
        It skips any pellets that are within a CONSTANT distance of any normal ghost

        If no pellets are found, it tries to run away from all ghosts
        """

        safe_pellets = [
            (x, y)
            for x in range(GRID_WIDTH)
            for y in range(GRID_HEIGHT)
            if self.state.pelletAt(x, y) and self._is_pellet_safe((x, y))
        ]

        try:
            x, y = min(
                safe_pellets,
                key=lambda point: self.state.pacmanLoc.distance_to_overload(point)
                - self.heuristic._cluster_heuristic(point),
            )

            closest_safe_pellet = Location(self.state)
            closest_safe_pellet.update((x << 8) | y)
            return closest_safe_pellet

        except Exception as e:
            print(f"Error in _find_closest_safe_pellet: {e}")
            return self._get_away_from_ghosts_when_cant_find_pellets()

    def _get_away_from_ghosts_when_cant_find_pellets(self):
        print("No pellets found, running away from ghosts")
        ghost_plans = [
            next_move_in_direction(g.location, g.guessPlan()) for g in self.state.ghosts
        ]

        all_possible_moves = map(
            lambda d: next_move_in_direction(self.state.pacmanLoc, d), ALL_DIRECTIONS
        )
        # Remove any moves that hit a wall or a ghost is planning to move to
        valid_moves = filter(
            lambda loc: not self.state.wallAt(loc.row, loc.col)
            and loc not in ghost_plans,
            all_possible_moves,
        )

        # If there are no possible moves, stay in the current location
        if not valid_moves:
            return self.state.pacmanLoc

        normal_ghosts = [g for g in self.state.ghosts if not g.isFrightened()]
        best_move = max(
            valid_moves,
            key=lambda move: min(move.distance_to(g.location) for g in normal_ghosts),
        )

        return best_move

    def _get_next_move(self) -> Directions:
        target = self._get_target()
        start = self.state.pacmanLoc

        if not self.path or len(self.path) == 0:
            print("compute...")
            self.path = self._algo(start)
            print("done")

        if self.path and len(self.path) > 0:
            _move = self.path.pop(-1)
            move = location_to_direction(start, _move)
            print(start, _move, direction_to_elec_move(move))
            return move

        print("No path found")
        return Directions.NONE

    def _add_decision_iteration(self, gameState, decision_node, depth):
        ghost_plans = [
            next_move_in_direction(g.location, g.guessPlan()) for g in gameState.ghosts
        ]

        all_possible_moves = map(
            lambda d: (d, next_move_in_direction(gameState.pacmanLoc, d)), ALL_DIRECTIONS
        )

        valid_moves = filter(
            lambda loc: not gameState.wallAt(loc[1].row, loc[1].col)
            and loc[1] not in ghost_plans,
            all_possible_moves,
        )

        for move in valid_moves:
            state_copy = copy.deepcopy(gameState) # PRIORITY FIX!

            node = None

            if state_copy.simulateAction(1, move[0]):
                h = Heuristic(state_copy)
                node = DecisionNode(h.get_overall_heuristic(), state_copy.pacmanLoc)
            else:
                node = DecisionNode(float("inf"), state_copy.pacmanLoc)

            decision_node.add_child(node)

            if depth == MINMAX_ITERATIONS:
                return
            else:
                self._add_decision_iteration(state_copy, node, depth+1)

    def _build_decision_tree(self, gameState, start: Location) -> DecisionNode:
        self.heuristic = Heuristic(gameState)
        root = DecisionNode(self.heuristic.get_overall_heuristic(), start)
        self._add_decision_iteration(gameState, root, 1)
        return root

    def _algo(self, start: Location) -> List[Location]:
        decision_tree = self._build_decision_tree(self.state, self.state.pacmanLoc)
        path = decision_tree.minmax_path()
        print("heuristic score:", path[0])
        p = path[1].copy()
        p.reverse()
        print("planned path:")
        for x in p:
            print((x.row, x.col))
        return path[1][:-1]

    async def decisionLoop(self) -> None:
        while self.state.isConnected():
            if (
                len(self.state.writeServerBuf) > 0
                or self.state.gameMode == GameModes.PAUSED.value
            ):
                await asyncio.sleep(0.01)  # change if pacman isn't moving as expected
                continue

            self.state.lock()
            
            if measure_time_enabled:
                start_time = time.time()  # Start timer
                
            next_move = self._get_next_move()
            
            if measure_time_enabled:
                end_time = time.time()  # End timer
                with open("time_log.txt", "a") as file:
                    file.write(f"{end_time-start_time}\n")
            
            elec_move = direction_to_elec_move(next_move)

            if "-elec" in sys.argv:
                move_robot(1, elec_move)

            self.state.queueAction(4, next_move)
            self.state.unlock()
