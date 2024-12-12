import asyncio
from typing import List, Tuple, Optional, Dict
from dataclasses import dataclass
import copy
import time
from collections import defaultdict
from gameState import GameState, Directions, Location, GameModes, GhostColors, D_ROW, D_COL, reversedDirections
from heuristic import Heuristic
from expectimax import ExpectimaxDecisionModule

DISTANCE_THRESHOLD = 5
SUPER_PELLET_POSITIONS: List[Tuple[int, int]] = [(3, 1), (3, 26), (23, 1), (23, 26)]

class ProbabilisticExpectimaxDecisionModule(ExpectimaxDecisionModule):
    """
    The same as the expectimax decision module except using posterior estimation for the 
    ghost movement probabilities in 'Frightened' mode
    """
    def __init__(self, state: GameState) -> None:
        super(ProbabilisticExpectimaxDecisionModule, self).__init__(state)
        
        self.GHOST_PROBS = {
            'chase': 1.0,    # probability ghost follows chase behavior
            'scatter': 0.7,  # probability ghost follows scatter behavior
            # 'fightened' probabilities dynamically calulcated
        }

        # Alphas for the three directions for a Dirichlet prior; how likely the ghost
        # is to move in that direction
        self.dirichlet_prior_alphas = {
            'forward': 6.0,
            'turn': 4.0,
            'reverse': 1.0
        }

        # Move counts for the forward, reverse, and turn in scattered mode
        self.move_counts_in_frightened = {
            'forward': 0,
            'turn': 0,
            'reverse': 0
        }

        # Stores history of ghost moves in the frightened state
        self.frightened_ghost_moves = {
            GhostColors.RED: [],
            GhostColors.CYAN: [],
            GhostColors.ORANGE: [],
            GhostColors.PINK: []
        }

    def get_frightened_ghost_plans(self) -> Dict[GhostColors, Directions]:
        """
        Returned the planned directions of frightened ghosts
        """
        return {ghost.color: ghost.plannedDirection for ghost in self.state.ghosts if ghost.isFrightened()}

    def determine_direction(self, direction: Directions, previous_direction: Directions) -> str:

        if previous_direction: # Previous direction is not Directions.NONE
            if direction == previous_direction:
                return 'forward'
            elif direction == reversedDirections[previous_direction]:
                return 'reverse'
            else:
                return 'turn'


    def get_frightened_probabilities(self) -> Dict[str, float]:
        """
        Returns the probabilities for going in the forward, reverse, and turn directions.
        Finds the probabilites by MAP estimation for a multinomial distribution with K = 3 
        using a Dirichlet prior. 
        
        Maximizes the posterior p(p|counts) where p is a probability vector (p_forward, p_reverse, p_turn) 
        and counts is a vector (n_forward, n_reverse, n_turn) representing the frequency that 
        ghosts choose that direction
        """
        posterior_forward_alpha = self.dirichlet_prior_alphas['forward'] + self.move_counts_in_frightened['forward']
        posterior_reverse_alpha = self.dirichlet_prior_alphas['reverse'] + self.move_counts_in_frightened['reverse']
        posterior_turn_alpha = self.dirichlet_prior_alphas['turn'] + self.move_counts_in_frightened['turn']

        total = posterior_forward_alpha + posterior_reverse_alpha + posterior_turn_alpha

        p_forward = (posterior_forward_alpha - 1) / (total - 3)
        p_reverse = (posterior_reverse_alpha - 1) / (total - 3)
        p_turn = (posterior_turn_alpha - 1) / (total - 3)

        return {
            'forward': max(0, p_forward),
            'reverse': max(0, p_reverse),
            'turn': max(0, p_turn)
        }


    def get_ghost_moves(self, state: GameState, ghost_index: int) -> List[Tuple[GameState, float]]:
        ghost = state.ghosts[ghost_index]
        if ghost.spawning:
            return [(state, 1.0)]

        moves = []
        possible_dirs = []
        
        for direction in [Directions.UP, Directions.DOWN, 
                         Directions.LEFT, Directions.RIGHT]:
            next_row = ghost.location.row + D_ROW[direction]
            next_col = ghost.location.col + D_COL[direction]
            if not state.wallAt(next_row, next_col):
                possible_dirs.append(direction)

        curr_dir = ghost.location.getDirection()
        
        if ghost.isFrightened():
            probs = self.get_frightened_probabilities()
            for direction in possible_dirs:
                if direction == curr_dir:
                    prob = probs['forward']
                elif direction == reversedDirections[curr_dir]:
                    prob = probs['reverse']
                else:
                    prob = probs['turn'] / 2
                
                if prob > 0:
                    new_state = copy.deepcopy(state)
                    new_ghost = new_state.ghosts[ghost_index]
                    new_ghost.location.setDirection(direction)
                    new_ghost.location.advance()
                    moves.append((new_state, prob))
        else:
            # normal ghost behavior
            ghost.guessPlan() 
            intended_dir = ghost.plannedDirection
            base_prob = (self.GHOST_PROBS['chase'] 
                        if state.gameMode == GameModes.CHASE 
                        else self.GHOST_PROBS['scatter'])
            
            for direction in possible_dirs:
                if direction == intended_dir:
                    prob = base_prob
                else:
                    prob = (1 - base_prob) / (len(possible_dirs) - 1)
                
                new_state = copy.deepcopy(state)
                new_ghost = new_state.ghosts[ghost_index]
                new_ghost.location.setDirection(direction)
                new_ghost.location.advance()
                moves.append((new_state, prob))

        # normalize probabilities
        total_prob = sum(prob for _, prob in moves)
        moves = [(state, prob/total_prob) for state, prob in moves]
        
        return moves


    def _get_next_move(self) -> Directions:
        if self.state.gameMode == GameModes.PAUSED:
            return Directions.NONE
            
        result = self.expectimax(self.state, self.MAX_DEPTH, 0)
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

            frightened_ghost_plans = self.get_frightened_ghost_plans()
            if frightened_ghost_plans:
                for ghost, dir in frightened_ghost_plans:

                    if dir: # Direction is not Directions.NONE
                        if not self.frightened_ghost_moves[ghost]: # List is empty -> no moves in frightened move yet for this ghost
                            self.frightened_ghost_moves[ghost].append(dir)
                            continue
                        else:
                            prev_dir = self.frightened_ghost_moves[ghost][-1]

                            if prev_dir: # Previous move is not Directions.NONE
                                self.move_counts_in_frightened[self.determine_direction(dir, prev_dir)] += 1
                            else: # If it is, find the first instance where the previous move is not Direction.None. If all are None, then use None
                                prev_dir = next((direc for direc in reversed(self.frightened_ghost_moves[ghost]) if direc is not None), None)
                                if prev_dir:
                                    self.move_counts_in_frightened[self.determine_direction(dir, prev_dir)] += 1

                    self.frightened_ghost_moves[ghost].append(dir)

            self.state.queueAction(4, next_move)
            
            self.state.unlock()
            await asyncio.sleep(0.01)