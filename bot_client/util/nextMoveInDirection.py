from gameState import Location, Directions


def next_move_in_direction(
    current_location: Location, direction: Directions
) -> Location:
    row, col = current_location.row, current_location.col
    new_location = Location(None)

    match direction:
        case Directions.UP:
            row -= 1
        case Directions.DOWN:
            row += 1
        case Directions.LEFT:
            col -= 1
        case Directions.RIGHT:
            col += 1

    new_location.update((row << 8) | col)

    return new_location
