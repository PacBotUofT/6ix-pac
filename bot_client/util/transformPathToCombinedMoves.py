from typing import List, Tuple
from gameState import Location, Directions
from .locationToDirection import location_to_direction


def transform_path_to_combined_moves(path: List[Location]) -> Tuple[Directions, int]:
    move = None
    num_continuous_moves = 0

    for i in range(len(path) - 1):
        p, n = path[i], path[i + 1]
        if move is None:
            move = location_to_direction(p, n)
            num_continuous_moves = 1
        else:
            if move == location_to_direction(p, n):
                num_continuous_moves += 1
            else:
                break

    return (move, num_continuous_moves)
