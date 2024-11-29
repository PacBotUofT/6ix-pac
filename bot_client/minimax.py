import asyncio
import heapq
from typing import List, Tuple, Optional, Dict
from dataclasses import dataclass
import copy
import time
from gameState import GameState, Directions, Location, GameModes, GhostColors, D_ROW, D_COL
from heuristic import Heuristic, DISTANCE_THRESHOLD
from util import location_to_direction, next_move_in_direction

@dataclass
class MinimaxResult:
    score: float
    direction: Optional[Directions]

class TranspositionTable:
    def __init__(self, max_size: int = 10000):
        self.table: Dict[str, Tuple[float, int, Optional[Directions]]] = {}
        self.max_size = max_size

    def store(self, state: GameState, depth: int, score: float, direction: Optional[Directions]) -> None:
        if len(self.table) >= self.max_size:
            self.table.clear()  # simple clearing
        
        key = self._get_key(state)
        self.table[key] = (score, depth, direction)

    def lookup(self, state: GameState) -> Optional[Tuple[float, int, Optional[Directions]]]:
        key = self._get_key(state)
        return self.table.get(key)

    # create a simple hash of relevant state info
    def _get_key(self, state: GameState) -> str:
        key_parts = [
            f"p{state.pacmanLoc.row},{state.pacmanLoc.col}",
            f"m{state.gameMode}",
            *[f"g{g.location.row},{g.location.col},{g.frightSteps}" for g in state.ghosts],
        ]
        return "|".join(key_parts)

class MinimaxDecisionModule:
    def __init__(self, state: GameState) -> None:
        self.state = state
        self.heuristic = Heuristic(state)
        self.previous_location = self.state.pacmanLoc
        self.same_move_counter = 0
        self.hc_move: Directions | None = None
        self.MAX_DEPTH = 4  
        self.INFINITY = float('inf')
        self.transposition_table = TranspositionTable()
        self.move_ordering_scores = {
            Directions.UP: 0.0,
            Directions.DOWN: 0.0,
            Directions.LEFT: 0.0,
            Directions.RIGHT: 0.0,
        }

    def evaluate_state(self, state: GameState, curr_location: Location) -> float:
        target = self._get_target_for_eval(state)
        heuristic_score = self.heuristic.get_overall_heuristic(curr_location, target)
        
        game_score = self._calculate_game_score(state)
        safety_score = self._evaluate_safety(state)
        opportunity_score = self._evaluate_opportunities(state)
        
        # weighted score
        total_score = (
            heuristic_score * 0.4 +
            game_score * 0.3 +
            safety_score * 0.2 +
            opportunity_score * 0.1
        )
        
        return total_score

    def _get_target_for_eval(self, state: GameState) -> Location:
        closest_pellet = self._find_closest_safe_pellet(state)
        
        # frightened ghosts nearby --> consider them as targets
        frightened_ghosts = [g for g in state.ghosts if g.isFrightened() and not g.spawning]
        if frightened_ghosts:
            closest_ghost = min(frightened_ghosts, 
                              key=lambda g: state.pacmanLoc.distance_to(g.location))
            if state.pacmanLoc.distance_to(closest_ghost.location) < 5:
                return closest_ghost.location
                
        return closest_pellet

    def _calculate_game_score(self, state: GameState) -> float:
        score = state.currScore * 1.0
        
        # we add bonus for remaining lives
        score += state.currLives * 500
        
        # we add bonus for power pellets based on ghost proximity
        for row, col in [(3, 1), (3, 26), (23, 1), (23, 26)]:
            if state.superPelletAt(row, col):
                nearby_ghosts = sum(1 for g in state.ghosts 
                                  if not g.isFrightened() and 
                                  g.location.distance_to_overload((row, col)) < 8)
                if nearby_ghosts > 0:
                    score += 200 * nearby_ghosts
        
        return score

    def _evaluate_safety(self, state: GameState) -> float:
        safety_score = 0.0
        
        # compute distance to each ghost & assess threat level
        for ghost in state.ghosts:
            dist = state.pacmanLoc.distance_to(ghost.location)
            if ghost.isFrightened():
                # frightened ghosts are opportunities
                safety_score += max(0, (8 - dist)) * 50
            else:
                # normal ghosts are threats
                if dist < 4:
                    safety_score -= (4 - dist) * 1000
                elif dist < 8:
                    safety_score -= (8 - dist) * 100
        
        return safety_score

    def _evaluate_opportunities(self, state: GameState) -> float:
        opportunity_score = 0.0
        
        # value of collecting multiple pellets
        pellet_count = 0
        for row in range(max(0, state.pacmanLoc.row - 3), 
                        min(31, state.pacmanLoc.row + 4)):
            for col in range(max(0, state.pacmanLoc.col - 3), 
                           min(28, state.pacmanLoc.col + 4)):
                if state.pelletAt(row, col):
                    pellet_count += 1
        opportunity_score += pellet_count * 50
        
        # value of power pellet opportunities
        for ghost in state.ghosts:
            if ghost.isFrightened():
                dist = state.pacmanLoc.distance_to(ghost.location)
                if dist < ghost.frightSteps / 2:  # can we reach the ghost?
                    opportunity_score += (200 * (2 ** len([g for g in state.ghosts 
                                        if g.isFrightened()])))
        
        return opportunity_score

    def get_legal_moves(self, state: GameState) -> List[Directions]:
        legal_moves = []
        scores = []
        
        for direction in [Directions.UP, Directions.DOWN, 
                         Directions.LEFT, Directions.RIGHT]:
            next_row = state.pacmanLoc.row + D_ROW[direction]
            next_col = state.pacmanLoc.col + D_COL[direction]
            
            if not state.wallAt(next_row, next_col):
                # score the move based on historical success & quick heuristics
                score = self.move_ordering_scores[direction]
                
                # add immediate rewards
                if state.pelletAt(next_row, next_col):
                    score += 10
                if state.superPelletAt(next_row, next_col):
                    score += 50
                    
                # consider ghost positions
                for ghost in state.ghosts:
                    dist = abs(next_row - ghost.location.row) + abs(next_col - ghost.location.col)
                    if ghost.isFrightened():
                        score += max(0, (8 - dist)) * 5
                    else:
                        if dist < 4:
                            score -= (4 - dist) * 100
                
                legal_moves.append(direction)
                scores.append(score)
        
        # sort moves by score
        return [x for _, x in sorted(zip(scores, legal_moves), reverse=True)]

    def simulate_move(self, state: GameState, direction: Directions) -> GameState:
        new_state = copy.deepcopy(state)
        
        # update Pacman position
        new_state.pacmanLoc.setDirection(direction)
        new_state.pacmanLoc.advance()
        
        # collect items & update game state
        new_state.collectPellet(new_state.pacmanLoc.row, new_state.pacmanLoc.col)
        new_state.collectFruit(new_state.pacmanLoc.row, new_state.pacmanLoc.col)
        
        # ghost simulation
        for ghost in new_state.ghosts:
            if not ghost.spawning:
                ghost.guessPlan()
                ghost.move()
        
        return new_state

    def minimax(self, state: GameState, depth: int, alpha: float, beta: float, 
                maximizing_player: bool, start_time: float) -> MinimaxResult:

        if time.time() - start_time > 0.05:
            return MinimaxResult(self.evaluate_state(state, state.pacmanLoc), None)
        
        # transposition table lookup
        tt_entry = self.transposition_table.lookup(state)
        if tt_entry and tt_entry[1] >= depth:
            return MinimaxResult(tt_entry[0], tt_entry[2])
        
        # terminal conditions
        if depth == 0 or state.numPellets() == 0:
            eval_score = self.evaluate_state(state, state.pacmanLoc)
            self.transposition_table.store(state, depth, eval_score, None)
            return MinimaxResult(eval_score, None)
            
        if not state.safetyCheck():
            return MinimaxResult(-self.INFINITY, None)
            
        if maximizing_player:
            max_eval = MinimaxResult(-self.INFINITY, None)
            legal_moves = self.get_legal_moves(state)  
            
            for move in legal_moves:
                new_state = self.simulate_move(state, move)
                eval_result = self.minimax(new_state, depth - 1, alpha, beta, 
                                         False, start_time)
                
                if eval_result.score > max_eval.score:
                    max_eval.score = eval_result.score
                    max_eval.direction = move
                    # update move ordering scores
                    self.move_ordering_scores[move] = (
                        0.9 * self.move_ordering_scores[move] + 0.1 * eval_result.score
                    )
                    
                alpha = max(alpha, eval_result.score)
                if beta <= alpha:
                    break
            
            self.transposition_table.store(state, depth, max_eval.score, max_eval.direction)
            return max_eval
            
        else:
            min_eval = MinimaxResult(self.INFINITY, None)
            new_state = copy.deepcopy(state)
            
            # simulate ghost movements
            for ghost in new_state.ghosts:
                if not ghost.spawning:
                    ghost.guessPlan()
                    ghost.move()
                
            eval_result = self.minimax(new_state, depth - 1, alpha, beta, 
                                     True, start_time)
            min_eval.score = eval_result.score
            min_eval.direction = eval_result.direction
            
            self.transposition_table.store(state, depth, min_eval.score, min_eval.direction)
            return min_eval

    def _get_next_move(self) -> Directions:
        start_time = time.time()
        
        if self.state.gameMode == GameModes.PAUSED:
            return Directions.NONE
            
        result = self.minimax(
            self.state,
            self.MAX_DEPTH,
            -self.INFINITY,
            self.INFINITY,
            True,
            start_time
        )
        
        if result.direction is not None:
            # update move ordering scores w/ the chosen move
            self.move_ordering_scores[result.direction] = (
                0.9 * self.move_ordering_scores[result.direction] + 
                0.1 * result.score
            )
            
        return result.direction if result.direction is not None else Directions.NONE

    async def decisionLoop(self) -> None:
        left_count = 5
        right_count = 5
        while self.state.isConnected():
            if self.state.gameMode == GameModes.PAUSED.value:
                await asyncio.sleep(0.01)
                continue
                
            self.state.lock()
            
            self.hc_move = None
            if self.state.currLives == 3 and left_count > 0:
                left_count -= 1
                self.hc_move = Directions.LEFT
            elif self.state.currLives == 2 and right_count > 0:
                right_count -= 1
                self.hc_move = Directions.RIGHT

            next_move = (
                self.hc_move if self.hc_move is not None else self._get_next_move()
            )
                
            self.state.queueAction(4, next_move)
            
            self.state.unlock()
            await asyncio.sleep(0.01)