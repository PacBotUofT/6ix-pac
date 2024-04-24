package game

import (
	"encoding/json"
	"log"
)

/***************************** Interpret Commands *****************************/

// helper function to give best coordinate if there's a wall
func (gs *gameState) findBestCoordinates(row int8, col int8) (int8, int8) {
	radius := int8(1)

	for {
		// Check surrounding cells within the radius
		for dr := -radius; dr <= radius; dr++ {
			for dc := -radius; dc <= radius; dc++ {
				// Skip the center cell
				if dr == 0 && dc == 0 {
					continue
				}

				// Calculate the coordinates of the current cell
				newRow, newCol := row+dr, col+dc

				// Check if the cell is within bounds and not a wall
				if newRow >= 0 && newCol >= 0 && !gs.wallAt(newRow, newCol) {
					return newRow, newCol
				}
			}
		}

		// Increase the search radius
		radius++
	}
}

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

		checkWall := gs.wallAt(updateStruct.row, updateStruct.col)

		if checkWall {
			updateStruct.row, updateStruct.col = gs.findBestCoordinates(updateStruct.row, updateStruct.col)
		}
		pLoc.updateCoords(updateStruct.row, updateStruct.col)
		gs.collectPellet(updateStruct.row, updateStruct.col)

		return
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

	// Absolute position (from tracking)
	case 'x':
		if len(msg) != 3 {
			log.Println("\033[35m\033[1mERR:  Invalid position update " +
				"(message type 'x'). Ignoring...\033[0m")
			return
		}
		gs.movePacmanAbsolute(int8(msg[1]), int8(msg[2]))
	}

}
