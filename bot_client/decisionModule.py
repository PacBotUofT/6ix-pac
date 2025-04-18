import asyncio
import heapq
from typing import List, Tuple
from algo import Node
from heuristic import Heuristic
from target import TargetSelector
from util import location_to_direction, direction_to_elec_move, next_move_in_direction
from gameState import GameState, Directions, Location, GameModes
import sys
import time

import websockets
from websockets.exceptions import ConnectionClosedError  # type: ignore

measure_time_enabled = "-measure-time" in sys.argv
shouldRunElec = "-elec" in sys.argv
showPrintStatements = "-debug" in sys.argv


DISTANCE_THRESHOLD = 5

ALL_DIRECTIONS = [
    Directions.UP,
    Directions.DOWN,
    Directions.LEFT,
    Directions.RIGHT,
]

SUPER_PELLET_POSITIONS: List[Tuple[int, int]] = [(3, 1), (3, 26), (23, 1), (23, 26)]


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
        self.target = TargetSelector(state)
        self.previous_location = self.state.pacmanLoc
        self.same_move_counter = 0
        self.hc_move: Directions | None = None

        self.next_queued_action = None
        self.last_queued_action = None
        self.sent = False

    async def create_server(self):
        print("serving")
        self.pi_server = await websockets.serve(self.pi_handle, "0.0.0.0", 3005)

    async def pi_handle(self, conn):
        while True:
            """
            print(self.last_queued_action, self.next_queued_action, self.sent)
            if self.last_queued_action != self.next_queued_action and not self.sent:
                await conn.send(self.next_queued_action)
                self.sent = True
            """
            if self.next_queued_action is not None:
                await conn.send(self.next_queued_action)
                print("sent ", self.next_queued_action)
            await asyncio.sleep(0)

    # TODO: Consider chase vs scatter mode.
    def _get_target(self) -> Location:

        try:
            self.target.location = self.target.decide_target_location()
            # if None - go for the closest pellet.
            if self.target.location is None or not self._is_pellet_safe(
                self.target.location
            ):

                self.target.location = self._find_closest_safe_pellet()

            return self.target.location

        except Exception as e:
            print(f": {e}")
            return self._get_away_from_ghosts_when_cant_find_pellets()

    def _is_pellet_safe(self, pellet: Location) -> bool:
        if type(pellet) is not Location:
            pelletLoc = Location(self.state)
            pelletLoc.update((pellet[0] << 8) | pellet[1])
            pellet = pelletLoc

        normal_ghosts = [g for g in self.state.ghosts if not g.isFrightened()]
        return all(
            pellet.distance_to(g.location) > DISTANCE_THRESHOLD for g in normal_ghosts
        )

    def are_pellets_in_core(self) -> bool:
        return any(
            self.state.pelletAt(x, y) for x in range(5, 23) for y in range(5, 23)
        )

    def _find_closest_safe_pellet(self) -> Location:
        """
        Find the closest pellet to the current location of Pacman
        It skips any pellets that are within a CONSTANT distance of any normal ghost

        If no pellets are found, it tries to run away from all ghosts
        """
        low, high_x, high_y = 1, 29, 26
        if (
            self.state.gameMode == GameModes.SCATTER
            and self.are_pellets_in_core() is True
        ):
            low = 5
            high_x = 23
            high_y = 23

        safe_pellets = [
            (x, y)
            for x in range(low, high_x + 1)
            for y in range(low, high_y + 1)
            if self.state.pelletAt(x, y)
            and self._is_pellet_safe((x, y))
            and (x, y) not in SUPER_PELLET_POSITIONS
        ]

        try:
            if not safe_pellets:
                return self._get_away_from_ghosts_when_cant_find_pellets()
                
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
        # print("No pellets found, running away from ghosts")
        try:
            ghost_plans = [
                next_move_in_direction(g.location, g.guessPlan())
                for g in self.state.ghosts
            ]

            all_possible_moves = map(
                lambda d: next_move_in_direction(self.state.pacmanLoc, d),
                ALL_DIRECTIONS,
            )
            # Remove any moves that hit a wall or a ghost is planning to move to
            valid_moves = list(filter(
                lambda loc: not self.state.wallAt(loc.row, loc.col)
                and loc not in ghost_plans,
                all_possible_moves,
            ))

            # If there are no possible moves, stay in the current location
            if not valid_moves:
                return self.state.pacmanLoc

            normal_ghosts = [g for g in self.state.ghosts if not g.isFrightened()]
            if normal_ghosts:
                best_move = max(
                    valid_moves,
                    key=lambda move: min(
                        move.distance_to(g.location) for g in normal_ghosts
                    ),
                )

                return best_move
            return self.state.pacmanLoc
        except Exception as e:
            print(f"Error in _get_away_from_ghosts_when_cant_find_pellets: {e}")
            return self.state.pacmanLoc

    def _get_next_move(self) -> Directions:
        target_location = self._get_target()
        # need to insert the target logic here.

        start = self.state.pacmanLoc
        path = self._algo(start, target_location)
        if path is not None and len(path) > 0:
            _move = path[0]
            move = location_to_direction(start, _move)
            return move

        print("No path found")
        return Directions.NONE


    def _algo(self, start, target):
        start = (start.row, start.col)
        target = (target.row, target.col)
        open_list: list[Node] = list()
        closed_set = set()
        head = Node(start, None)
        head.g = 0
        head.h = self.heuristic.get_overall_heuristic(start, target)
        head.f = head.h

        heapq.heappush(open_list, head)

        while open_list:
            curr = heapq.heappop(open_list)
            if curr.position == target:
                path: list[tuple[int, int]] = []
                while curr.position != start:
                    try:
                        path.append(curr.position)
                        curr = curr.parent
                    except Exception as e:
                        print(f"Error: {e}")
                        break
                path.reverse()
                return path

            closed_set.add((curr.position[0], curr.position[1]))
            all_neighbors = map(
                lambda dir: (curr.position[0] + dir[0], curr.position[1] + dir[1]),
                [(1, 0), (-1, 0), (0, 1), (0, -1)],
            )

            valid_neighbors = filter(
                lambda pos: not self.state.wallAt(pos[0], pos[1]),
                all_neighbors,
            )

            for neighbor in valid_neighbors:
                if (neighbor[0], neighbor[1]) in closed_set:
                    continue
                node = Node(neighbor, curr)
                node.g = curr.g + 1
                node.h = self.heuristic.get_overall_heuristic(neighbor, target)
                node.f = node.g + node.h
                heapq.heappush(open_list, node)

        return None
    
    # def _algo(self, start: Location, target: Location) -> List[Location]:
        
    #     open_list: List[Node] = list()
    #     closed_set = set()
    #     head = Node(start, None)
    #     head.g = 0
    #     head.h = self.heuristic.get_overall_heuristic(start, target)
    #     head.f = head.h

    #     heapq.heappush(open_list, head)

    #     while open_list:
    #         curr = heapq.heappop(open_list)
    #         if curr.position.at(target.row, target.col):
    #             path: List[Location] = []
    #             while curr.position != start:
    #                 try:
    #                     path.append(curr.position)
    #                     curr = curr.parent
    #                 except Exception as e:
    #                     print(f"Error: {e}")
    #                     break
    #             path.reverse()
    #             return path

    #         closed_set.add(Location.__str__(curr.position))
    #         all_neighbors = map(
    #             lambda dir: (curr.position.row + dir[0], curr.position.col + dir[1]),
    #             [(1, 0), (-1, 0), (0, 1), (0, -1)],
    #         )

    #         valid_neighbors = filter(
    #             lambda pos: not self.state.wallAt(pos[0], pos[1]),
    #             all_neighbors,
    #         )

    #         for neighbor in valid_neighbors:
    #             if str(neighbor) in closed_set:
    #                 continue
    #             loc = Location(self.state)
    #             loc.update((neighbor[0] << 8) | neighbor[1])
    #             node = Node(loc, curr)
    #             node.g = curr.g + 1
    #             node.h = self.heuristic.get_overall_heuristic(loc, target)
    #             node.f = node.g + node.h
    #             heapq.heappush(open_list, node)

    #     return None

    async def decisionLoop(self) -> None:
        left_count = 5
        right_count = 5
        stationary_count = 0
        STATIONARY_MAX_T = 1.0
        prev_loc = None

        while self.state.isConnected():
            if self.state.gameMode == GameModes.PAUSED:
                #print("paused")
                await asyncio.sleep(0.01)  # change if pacman isn't moving as expected
                continue

            if len(self.state.writeServerBuf):
                print("write")
                await asyncio.sleep(0)
                continue

            self.state.lock()

            self.hc_move = None
            if self.state.currLives == 3 and left_count > 0:
                left_count -= 1
                self.hc_move = Directions.LEFT
            elif self.state.currLives == 2 and right_count > 0:
                right_count -= 1
                self.hc_move = Directions.RIGHT

            if measure_time_enabled:
                start_time = time.time()  # Start timer

            if self.previous_location == self.state.pacmanLoc:
                self.same_move_counter += 1

                # if self.same_move_counter >= 4:
                    # self.same_move_counter = 2
                    # self.elec.motor_spin(-1, 0.25)
                    # time.sleep(0.3)
                    # self.elec.set_orientation()
            else:
                self.same_move_counter = 0
                self.previous_location = self.state.pacmanLoc


            if measure_time_enabled:
                end_time = time.time()  # End timer
                with open("time_log.txt", "a") as file:
                    file.write(f"{end_time-start_time}\n")

            next_move = (
                self.hc_move if self.hc_move is not None else self._get_next_move()
            )

            if shouldRunElec:
                self.state.queueAction(1, next_move)
                next_move = direction_to_elec_move(next_move)
                print(next_move)
                self.last_queued_action = self.next_queued_action
                self.next_queued_action = next_move
                self.sent = False
            else:
                self.state.queueAction(1, next_move)
            print(next_move)

            self.state.unlock()
            await asyncio.sleep(0.03)
