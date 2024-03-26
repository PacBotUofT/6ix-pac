package game

import (
	"encoding/json"
	"log"
)

/***************************** Interpret Commands *****************************/

// Convert byte messages from clients into commands to the game state
func (gs *gameState) interpretCommand(msg []byte) {

	// Log the command if necessary
	if getCommandLogEnable() {
		if len(msg) > 1 {
			log.Printf("\033[2m\033[35mCOMM: %c %v\033[0m", msg[0], msg[1:])
		} else {
			log.Printf("\033[2m\033[35mCOMM: %c\033[0m", msg[0])
		}
	}

	var data struct {
		X int `json:"x"`
		Y int `json:"y"`
	}

	// Unmarshal the message into the data struct
	err := json.Unmarshal([]byte(msg), &data)

	if err == nil {
		x := data.X
		y := data.Y

		// this block allows pacman to jump
		pLoc := gs.pacmanLoc

		type locationState struct {
			row int8  // Row
			col int8  // Col
			dir uint8 // Index of the direction, within the direction arrays
		}

		// Update the coordinates of the pacman location
		updateStruct := locationState{
			row: int8(y),
			col: int8(x),
			dir: pLoc.dir,
		}

		pLoc.updateCoords(updateStruct.row, updateStruct.col)

		return

		moveDirection := determineMoveDirection(gs, x, y)
		msg[0] = byte(moveDirection)
	}

	// Decide the command type based on the first byte
	switch msg[0] {

	// Pause command
	case 'p':
		gs.pause()

	// Play command
	case 'P':
		gs.play()

	// Move up (decrease row index)
	case 'w':
		gs.movePacmanDir(up)

	// Move left (decrease column index)
	case 'a':
		gs.movePacmanDir(left)

	// Move down (increase row index)
	case 's':
		gs.movePacmanDir(down)

	// Move right (increase column index)
	case 'd':
		gs.movePacmanDir(right)
	}

}

// Helper function to determine move direction based on coordinates and current location
// Helper function to determine move direction based on coordinates and current location
func determineMoveDirection(gs *gameState, x int, y int) rune {

	// Calculate the direction based on coordinates and current location
	deltaX := x - int(gs.pacmanLoc.row)
	deltaY := y - int(gs.pacmanLoc.col)

	log.Println("x=", x, "y=", y)
	log.Println("gs.pacmanLoc.row: ", gs.pacmanLoc.row, "gs.pacmanLoc.col: ", gs.pacmanLoc.col)
	log.Println("deltaX: ", deltaX, "deltaY: ", deltaY)

	switch {
	case deltaX == -1:
		return 'w'
	case deltaX == 1:
		return 's'
	case deltaY == -1:
		return 'a'
	case deltaY == 1:
		return 'd'
	default:
		return ' '
	}
}
