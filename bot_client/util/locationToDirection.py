from gameState import Location


def location_to_direction(p: Location, n: Location):
    try:
        if p.row == n.row:
            if p.col < n.col:
                return "d"
            else:
                return "a"
        else:
            if p.row < n.row:
                return "s"
            else:
                return "w"
    except:
        return None
