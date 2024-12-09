import asyncio
from typing import List, Tuple, Optional, Dict
from dataclasses import dataclass
import copy
import time
from collections import defaultdict
from gameState import GameState, Directions, Location, GameModes, D_ROW, D_COL, reversedDirections
from heuristic import Heuristic

DISTANCE_THRESHOLD = 5
SUPER_PELLET_POSITIONS: List[Tuple[int, int]] = [(3, 1), (3, 26), (23, 1), (23, 26)]

@dataclass
class ExpectimaxResult:
    score: float
    direction: Optional[Directions]

class TranspositionTable:
    def __init__(self, max_size: int = 10000):
        self.table: Dict[str, Tuple[float, int, Optional[Directions]]] = {}
        self.max_size = max_size
        self.move_history: Dict[Tuple[int, int, Directions], float] = defaultdict(float)

    def _get_key(self, state: GameState, depth: int, agent_index: int) -> str:
        key_parts = [
            f"p{state.pacmanLoc.row},{state.pacmanLoc.col}",
            f"d{depth}",
            f"a{agent_index}",
            f"m{state.gameMode}",
            *[f"g{g.location.row},{g.location.col},{g.frightSteps},{g.spawning}"
              for g in state.ghosts]
        ]
        return "|".join(key_parts)

    def lookup(self, state: GameState, depth: int, agent_index: int) -> Optional[ExpectimaxResult]:
        key = self._get_key(state, depth, agent_index)
        if key in self.table:
            score, stored_depth, direction = self.table[key]
            if stored_depth >= depth:
                return ExpectimaxResult(score, direction)
        return None

    def store(self, state: GameState, depth: int, agent_index: int, 
             result: ExpectimaxResult) -> None:
        if len(self.table) >= self.max_size:
            self.table.clear()
        key = self._get_key(state, depth, agent_index)
        self.table[key] = (result.score, depth, result.direction)

    def update_history(self, pos: Tuple[int, int], direction: Directions, 
                      score: float) -> None:
        key = (pos[0], pos[1], direction)
        self.move_history[key] = self.move_history[key] * 0.95 + score * 0.05

    def get_move_score(self, pos: Tuple[int, int], direction: Directions) -> float:
        return self.move_history[(pos[0], pos[1], direction)]

class ProbabilisticExpectimaxDecisionModule:
    """
    The same as the expectimax decision module except using posterior estimation for the 
    ghost movement probabilities in 'Frightened' mode
    """
    def __init__(self, state: GameState) -> None:
        self.state = state
        self.heuristic = Heuristic(state)
        self.previous_location = self.state.pacmanLoc
        self.same_move_counter = 0
        self.hc_move: Directions | None = None
        self.MAX_DEPTH = 3
        self.INFINITY = float('inf')
        self.transposition_table = TranspositionTable()
        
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

    def evaluate_state(self, state: GameState) -> float:
        score = state.currScore * 1.0

        # pellet eval w/ different ranges
        pellet_value = 0
        close_pellets = 0
        power_pellet_value = 0
        
        # close range pellet check 
        for row in range(max(0, state.pacmanLoc.row - 3), 
                        min(31, state.pacmanLoc.row + 4)):
            for col in range(max(0, state.pacmanLoc.col - 3), 
                           min(28, state.pacmanLoc.col + 4)):
                if state.pelletAt(row, col):
                    dist = state.pacmanLoc.distance_to_overload((row, col))
                    if state.superPelletAt(row, col):
                        power_pellet_value += 50.0 / (dist + 1)
                    else:
                        pellet_value += 20.0 / (dist + 1)
                        close_pellets += 1

        # medium range pellet density --> cluster eval
        medium_pellets = 0
        for row in range(max(0, state.pacmanLoc.row - 6), 
                        min(31, state.pacmanLoc.row + 7)):
            for col in range(max(0, state.pacmanLoc.col - 6), 
                           min(28, state.pacmanLoc.col + 7)):
                if state.pelletAt(row, col):
                    medium_pellets += 1
        pellet_value += medium_pellets * 5

        # ghost eval
        ghost_value = 0
        scared_ghosts = []
        normal_ghosts = []
        
        for ghost in state.ghosts:
            dist = state.pacmanLoc.distance_to(ghost.location)
            if ghost.isFrightened():
                if not ghost.spawning:
                    scared_ghosts.append((ghost, dist))
            else:
                normal_ghosts.append((ghost, dist))

        # normal ghost avoidance
        for ghost, dist in normal_ghosts:
            if dist < 2:  # immediate danger
                ghost_value -= 10000
            elif dist < 4:  # close danger
                ghost_value -= 1000 * (4 - dist)
            elif dist < 8:  # awareness zone
                ghost_value -= 100 * (8 - dist)

        # scared ghost opportunities
        ghost_multiplier = 200  # base score for first ghost
        for ghost, dist in sorted(scared_ghosts, key=lambda x: x[1]):
            if dist < ghost.frightSteps:  # can we catch it in time?
                ghost_value += ghost_multiplier / (dist + 1)
                ghost_multiplier *= 2  # double points for subsequent ghosts

        # power pellet strategy
        if normal_ghosts:  # only care about power pellets if there are normal ghosts
            nearest_ghost_dist = min(d for _, d in normal_ghosts)
            if nearest_ghost_dist < 5:  # ghost is close, consider power pellets
                for row, col in SUPER_PELLET_POSITIONS:
                    if state.superPelletAt(row, col):
                        pp_dist = state.pacmanLoc.distance_to_overload((row, col))
                        if pp_dist < 8:  # nearby power pellet
                            power_pellet_value += 300 / (pp_dist + 1)

        survival_value = state.currLives * 500

        mode_multiplier = 1.2 if state.gameMode == GameModes.SCATTER else 1.0

        total_value = (
            score +
            pellet_value * mode_multiplier +
            power_pellet_value +
            ghost_value +
            survival_value
        )

        return total_value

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

    def expectimax(self, state: GameState, depth: int, agent_index: int) -> ExpectimaxResult:
        if depth == 0 or not state.safetyCheck() or state.numPellets() == 0:
            return ExpectimaxResult(self.evaluate_state(state), None)
        
        cached = self.transposition_table.lookup(state, depth, agent_index)
        if cached:
            return cached

        num_agents = len(state.ghosts) + 1
        
        # pacman's turn --> we maximize
        if agent_index == 0:
            return self._handle_pacman_turn(state, depth)
        
        # ghost's turn --> we take expectation
        else:
            return self._handle_ghost_turn(state, depth, agent_index, num_agents)

    def _handle_pacman_turn(self, state: GameState, depth: int) -> ExpectimaxResult:
        max_eval = ExpectimaxResult(-self.INFINITY, None)
        legal_moves = []
        
        # get legal moves w/ historical scores
        pos = (state.pacmanLoc.row, state.pacmanLoc.col)
        for direction in [Directions.UP, Directions.DOWN, 
                         Directions.LEFT, Directions.RIGHT]:
            next_row = state.pacmanLoc.row + D_ROW[direction]
            next_col = state.pacmanLoc.col + D_COL[direction]
            if not state.wallAt(next_row, next_col):
                score = self.transposition_table.get_move_score(pos, direction)
                legal_moves.append((direction, score))
        
        # sort moves by historical score
        legal_moves.sort(key=lambda x: x[1], reverse=True)
        
        for direction, _ in legal_moves:
            new_state = copy.deepcopy(state)
            new_state.pacmanLoc.setDirection(direction)
            new_state.pacmanLoc.advance()
            new_state.collectPellet(new_state.pacmanLoc.row, new_state.pacmanLoc.col)
            
            eval_result = self.expectimax(new_state, depth, 1)
            
            if eval_result.score > max_eval.score:
                max_eval.score = eval_result.score
                max_eval.direction = direction
                self.transposition_table.update_history(pos, direction, eval_result.score)
        
        self.transposition_table.store(state, depth, 0, max_eval)
        return max_eval

    def _handle_ghost_turn(self, state: GameState, depth: int, 
                          agent_index: int, num_agents: int) -> ExpectimaxResult:
        ghost_index = agent_index - 1
        next_agent = (agent_index + 1) % num_agents
        
        if next_agent == 0:
            depth -= 1

        ghost_moves = self.get_ghost_moves(state, ghost_index)
        
        if not ghost_moves:
            return ExpectimaxResult(self.evaluate_state(state), None)
        
        total_score = 0.0
        for ghost_state, probability in ghost_moves:
            eval_result = self.expectimax(ghost_state, depth, next_agent)
            total_score += eval_result.score * probability
        
        result = ExpectimaxResult(total_score, None)
        self.transposition_table.store(state, depth, agent_index, result)
        return result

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
                
            self.state.queueAction(4, next_move)
            
            self.state.unlock()
            await asyncio.sleep(0.01)