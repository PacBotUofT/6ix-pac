"""
Methods that could be added to GameState class

def find_nearest_scared_ghost(self) -> Union[Location, None]:
    ghosts = self.state.ghosts
    scared_ghosts = list(filter(lambda ghost: ghost.is_frightened(), ghosts))

    if len(scared_ghosts) == 0:
        return None

    return min(
        scared_ghosts,
        key=lambda ghost: self.state.pacmanLoc.distance_to(
            ghost.location.row, ghost.location.col
        ),
    ).location
"""

# Enum class (for game mode)
from enum import IntEnum

# Struct class (for processing)
from struct import unpack_from, pack

# Internal representation of walls
from walls import wallArr

# Deque to find closest pellet
from collections import deque

# Terminal colors for formatting output text
from terminalColors import *


class GameModes(IntEnum):
    """
    Enum of possible game modes
    """

    PAUSED = 0
    SCATTER = 1
    CHASE = 2


# Terminal colors, based on the game mode
GameModeColors = {
    GameModes.PAUSED: "\033[2m",
    GameModes.CHASE: "\033[33m",
    GameModes.SCATTER: "\033[32m",
}


class GhostColors(IntEnum):
    """
    Enum of possible ghost names
    """

    RED = 0
    PINK = 1
    CYAN = 2
    ORANGE = 3


class Directions(IntEnum):
    """
    Enum of possible directions
    """

    UP = 0
    LEFT = 1
    DOWN = 2
    RIGHT = 3
    NONE  = 4


class Location:
    """
    Location of an entity in the game engine
    """

    def __init__(self, state) -> None:
        """
        Construct a new location state object
        """
        # Relevant game state
        self.state: GameState = state

        self.rowDir: int = 0
        self.row: int = 32
        self.colDir: int = 0
        self.col: int = 32

    def update(self, loc_uint16: int) -> None:
        """
        Update a location, based on a 2-byte serialization
        """

        # Get the row and column bytes
        row_uint8: int = loc_uint16 >> 8
        col_uint8: int = loc_uint16 & 0xFF

        # Get the row direction (2's complement of first 2 bits)
        self.rowDir = row_uint8 >> 6
        if self.rowDir >= 2:
            self.rowDir -= 4

        # Get the row value (last 6 bits)
        self.row = row_uint8 & 0x3F

        # Get the col direction (2's complement of first 2 bits)
        self.colDir = col_uint8 >> 6
        if self.colDir >= 2:
            self.colDir -= 4

        # Get the column value (last 6 bits)
        self.col = col_uint8 & 0x3F

    def at(self, row: int, col: int):
        """
        Determine whether a row and column intersect with this location
        """

        # Check the compared position is not an empty location
        if (row >= 31) or (col >= 28):
            return False

		# Return whether the rows and columns both match
        return (self.row == row) and (self.col == col)

    def serialize(self) -> int:
        '''
		Serialize this location state into a 16-bit integer (two bytes)
		'''

		# Serialize the row byte
        row_uint8: int = (((self.rowDir & 0x03) << 6) | (self.row & 0x3f))

		# Serialize the column byte
        col_uint8: int = (((self.colDir & 0x03) << 6) | (self.col & 0x3f))

		# Return the full serialization
        return (row_uint8 << 8) | (col_uint8)

    def distance_to(self, other: "Location") -> float:
        """
        Determine the manhattan distance to a row and column
        """

        return abs(self.row - other.row) + abs(self.col - other.col)


class Ghost:
    """
    Location and auxiliary info of a ghost in the game engine
    """

    def __init__(self, color: GhostColors, state) -> None:
        """
        Construct a new ghost state object
        """
        self.state: GameState = state
        # Set the color for this ghost
        self.color: GhostColors = color
        self.location: Location = Location(state)
        self.frightCycles: int = 0
        self.spawning: bool = bool(True)

    def updateAux(self, auxInfo: int) -> None:
        '''
		Update auxiliary info (fright steps and spawning flag, 1 byte)
		'''

        self.frightSteps = auxInfo & 0x3f
        self.spawning = bool(auxInfo >> 7)

    def serializeAux(self) -> int:
        '''
		Serialize auxiliary info (fright steps and spawning flag, 1 byte)
		'''

        return (self.spawning << 7) | (self.frightSteps)

    def isFrightened(self) -> bool:
        '''
		Return whether this ghost is frightened
		'''

        return (self.frightSteps > 0)



class GameState:
    """
    Game state object for the Pacbot client, decoding the serialization
    from the server to make querying the game state simple.
    """

    def __init__(self) -> None:
        """
        Construct a new game state object
        """

        # Big endian format specifier
        self.format: str = ">"

        # Internal variable to lock the state
        self._locked: bool = False

        # Keep track of whether the client is connected
        self._connected: bool = False

        # Internal representation of walls:
        # 31 * 4 bytes = 31 * (32-bit integer bitset)
        self.wallArr: list[int] = wallArr

        # --- Important game state attributes (from game engine) ---#

        # 2 bytes
        self.currTicks: int = 0
        self.format += "H"

        # 1 byte
        self.updatePeriod: int = 12
        self.format += "B"

        # 1 byte
        self.gameMode: GameModes = GameModes.PAUSED
        self.format += "B"

        # 2 bytes
        self.modeSteps: int = 0
        self.modeDuration: int = 255
        self.format += 'BB'

        # 2 bytes
        self.currScore: int = 0
        self.format += "H"

        # 1 byte
        self.currLevel: int = 0
        self.format += "B"

        # 1 byte
        self.currLives: int = 3
        self.format += "B"

        # 4 * 3 bytes = 4 * (2 bytes location + 1 byte aux info)
        self.ghosts: list[Ghost] = [Ghost(color, self) for color in GhostColors]
        self.format += 'HBHBHBHB'

        # 2 byte location
        self.pacmanLoc: Location = Location(self)
        self.format += "H"

        # 2 byte location
        self.fruitLoc: Location = Location(self)
        self.format += "H"

        # 2 bytes
        self.fruitSteps: int = 0
        self.fruitDuration: int = 30
        self.format += 'BB'

        # 31 * 4 bytes = 31 * (32-bit integer bitset)
        self.pelletArr: list[int] = [0 for _ in range(31)]
        self.format += 31 * "I"

    def lock(self) -> None:
        """
        Lock the game state, to prevent updates
        """

        # Lock the state by updating the internal state variable
        self._locked = True

    def unlock(self) -> None:
        """
        Unlock the game state, to allow updates
        """

        # Unlock the state by updating the internal state variable
        self._locked = False

    def isLocked(self) -> bool:
        """
        Check if the game state is locked
        """

        # Unlock the state by updating the internal state variable
        return self._locked

    def setConnectionStatus(self, connected: bool) -> None:
        '''
		Set the connection status of this game state's client
		'''

		# Update the internal 'connected' state variable
        self._connected = connected

    def isConnected(self) -> bool:
        '''
		Check if the client attached to the game state is connected
		'''

		# Return the internal 'connected' state variable
        return self._connected

    def serialize(self) -> bytes:
        '''
		Serialize this game state into a bytes object (for policy state storage)
		'''

		# Return a serialization with the same format as server updates
        return pack(

			# Format string
			self.format,

			# General game info
			self.currTicks,
			self.updatePeriod,
			self.gameMode,
			self.modeSteps,
			self.modeDuration,
			self.currScore,
			self.currLevel,
			self.currLives,

			# Red ghost info
			self.ghosts[GhostColors.RED].location.serialize(),
			self.ghosts[GhostColors.RED].serializeAux(),

			# Pink ghost info
			self.ghosts[GhostColors.PINK].location.serialize(),
			self.ghosts[GhostColors.PINK].serializeAux(),

			# Cyan ghost info
			self.ghosts[GhostColors.CYAN].location.serialize(),
			self.ghosts[GhostColors.CYAN].serializeAux(),

			# Orange ghost info
			self.ghosts[GhostColors.ORANGE].location.serialize(),
			self.ghosts[GhostColors.ORANGE].serializeAux(),

			# Pacman location info
			self.pacmanLoc.serialize(),

			# Fruit location info
			self.fruitLoc.serialize(),
			self.fruitSteps,
			self.fruitDuration,

			# Pellet info
			*self.pelletArr
		)

    def update(self, serializedState: bytes, lockOverride: bool = False) -> None:
        '''
		Update this game state, given a bytes object from the client
		'''

		# If the state is locked, don't update it
        if self._locked and not lockOverride:
            return

        # Unpack the values based on the format string
        unpacked: tuple[int, ...] = unpack_from(self.format, serializedState, 0)

        # General game info
        self.currTicks    = unpacked[0]
        self.updatePeriod = unpacked[1]
        self.gameMode     = unpacked[2]
        self.modeSteps    = unpacked[3]
        self.modeDuration = unpacked[4]
        self.currScore    = unpacked[5]
        self.currLevel    = unpacked[6]
        self.currLives    = unpacked[7]

        # Red ghost info
        self.ghosts[GhostColors.RED].location.update(unpacked[8])
        self.ghosts[GhostColors.RED].updateAux(unpacked[9])

        # Pink ghost info
        self.ghosts[GhostColors.PINK].location.update(unpacked[10])
        self.ghosts[GhostColors.PINK].updateAux(unpacked[11])

        # Cyan ghost info
        self.ghosts[GhostColors.CYAN].location.update(unpacked[12])
        self.ghosts[GhostColors.CYAN].updateAux(unpacked[13])

        # Orange ghost info
        self.ghosts[GhostColors.ORANGE].location.update(unpacked[14])
        self.ghosts[GhostColors.ORANGE].updateAux(unpacked[15])

        # Pacman location info
        self.pacmanLoc.update(unpacked[16])

        # Fruit location info
        self.fruitLoc.update(unpacked[17])
        self.fruitSteps = unpacked[18]
        self.fruitDuration = unpacked[19]

        # Pellet info
        self.pelletArr = list[int](unpacked)[20:]

        # Display the game state (i.e., terminal printer)
        # self.display()

    def pelletAt(self, row: int, col: int):
        """
        Helper function to check if a pellet is at a given location
        """

        return bool((self.pelletArr[row] >> col) & 1)

    def wallAt(self, row: int, col: int):
        """
        Helper function to check if a wall is at a given location
        """

        return bool((self.wallArr[row] >> col) & 1)

    def superPelletAt(self, row: int, col: int) -> bool:
        '''
        Helper function to check if a super pellet is at a given location
        '''

        return self.pelletAt(row, col) and \
			((row == 3) or (row == 23)) and ((col == 1) or (col == 26))

    def fruitAt(self, row: int, col: int) -> bool:
        '''
		Helper function to check if a fruit is at a given location
		'''

        return (self.fruitSteps > 0) and (row == self.fruitLoc.row) and \
			(col == self.fruitLoc.col)

    def numPellets(self) -> int:
        '''
		Helper function to compute how many pellets are left in the maze
		'''

        return sum(row_arr.bit_count() for row_arr in self.pelletArr)
    
    def collectFruit(self, row: int, col: int) -> None:
        '''
		Helper function to collect a fruit for simulation purposes
		'''

        # Remove the fruit if we have collected it
        if self.fruitAt(row, col):
            self.currScore += 100
            self.fruitSteps = 0
            self.fruitLoc.row = 32
            self.fruitLoc.col = 32

        # Decrease the fruit steps to bring it closer to despawning
        if self.fruitSteps > 0:
            self.fruitSteps -= 1

        # If the fruit steps counter has expired, despawn it
        if self.fruitSteps == 0:
            self.fruitLoc.row = 32
            self.fruitLoc.col = 32

    def display(self):
        '''
		Helper function to display the game state in the terminal
		'''

		# Begin by outputting the tick number, colored based on the mode
        out: str = f'{GameModeColors[self.gameMode]}-------'\
                f' time = {self.currTicks:5d} -------\033[0m\n'

        # Loop over all 31 rows
        for row in range(31):

            # For each cell, choose a character based on the entities in it
            for col in range(28):

                # Red ghost
                if self.ghosts[GhostColors.RED].location.at(row, col):
                    scared = self.ghosts[GhostColors.RED].isFrightened()
                    out += f'{RED if not scared else BLUE}@{NORMAL}'

                # Pink ghost
                elif self.ghosts[GhostColors.PINK].location.at(row, col):
                    scared = self.ghosts[GhostColors.PINK].isFrightened()
                    out += f'{PINK if not scared else BLUE}@{NORMAL}'

                # Cyan ghost
                elif self.ghosts[GhostColors.CYAN].location.at(row, col):
                    scared = self.ghosts[GhostColors.CYAN].isFrightened()
                    out += f'{CYAN if not scared else BLUE}@{NORMAL}'

                # Orange ghost
                elif self.ghosts[GhostColors.ORANGE].location.at(row, col):
                    scared = self.ghosts[GhostColors.ORANGE].isFrightened()
                    out += f'{ORANGE if not scared else BLUE}@{NORMAL}'

                # Pacman
                elif self.pacmanLoc.at(row, col):
                    out += f'{YELLOW}P{NORMAL}'

                # Fruit
                elif self.fruitLoc.at(row, col):
                    out += f'{GREEN}f{NORMAL}'

                # Wall
                elif self.wallAt(row, col):
                    out += f'{DIM}#{NORMAL}'

                # Super pellet
                elif self.superPelletAt(row, col):
                    out += '●'

                # Pellet
                elif self.pelletAt(row, col):
                    out += '·'

                # Empty space
                else:
                    out += ' '

            # New line at end of row
            out += '\n'

        # Print the output, with a new line at end of display
        print(out)

    def find_closest_pellet(self, anchor: Location) -> Location:
        queue = deque([(anchor.row, anchor.col)])
        visited = set([anchor])

        while queue:
            pos = queue.popleft()
            row, col = pos

            if self.pelletAt(row, col) is True:
                loc = Location(self)
                loc.update((row << 8) | col)
                return loc

            for dr, dc in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
                new_row, new_col = row + dr, col + dc

                if (
                    0 <= new_row < 31
                    and 0 <= new_col < 28
                    and self.wallAt(new_row, new_col) is False
                    and (new_row, new_col) not in visited
                ):
                    queue.append((new_row, new_col))
                    visited.add((new_row, new_col))

        raise Exception("No pellet found")
