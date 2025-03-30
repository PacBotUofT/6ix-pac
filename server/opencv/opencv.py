import cv2
import numpy as np
import json
import websocket

SERVER_URL = "ws://localhost:3002/ws_endpoint"
ws = None  # Global variable to hold the WebSocket connection

sent_coordinates = None

# top-left, top-right, bottom-right, bottom-left
points = [
    (1405, 989),
    (232, 850),
    (601, 235),
    (1274, 333),
]

simulator_points = [
    [32, 50],
    [786, 78],
    [18, 779],
    [770, 779],
]

game_points = [
    [1, 1],
    [26, 1],
    [1, 30],
    [26, 30],
]

# Calculate the transformation matrix
# We'll calculate a, b, c, d from the formula: Game = [a b; c d] * Simulator
# Here we have two equations:
# game_x = a * simulator_x + b
# game_y = c * simulator_y + d

# For the first pair of points:
a = (game_points[1][0] - game_points[0][0]) / (
    simulator_points[1][0] - simulator_points[0][0]
)
b = game_points[0][0] - a * simulator_points[0][0]
c = (game_points[2][1] - game_points[0][1]) / (
    simulator_points[2][1] - simulator_points[0][1]
)
d = game_points[0][1] - c * simulator_points[0][1]


# Test the transformation
def transform_coordinates(simulator_x, simulator_y):
    game_x = a * simulator_x + b
    game_y = c * simulator_y + d

    # Game coordinates are bounded
    game_x = max(1, min(26, round(game_x)))
    game_y = max(1, min(30, round(game_y)))
    return int(game_x), int(game_y)


def establish_websocket_connection():
    global ws
    try:
        if not ws or not ws.connected:
            ws = websocket.create_connection(SERVER_URL)
            print("WebSocket connection established")
    except websocket.WebSocketException as err:
        print("WebSocket error:", err)
    except Exception as err:
        print("Error establishing WebSocket connection:", err)


def send_coordinates(x, y):
    global ws
    try:
        payload = {"x": x, "y": y}

        # Send the JSON payload over the WebSocket connection
        if ws and ws.connected:
            ws.send(json.dumps(payload))
        else:
            print("WebSocket connection not available. Reestablishing...")
            establish_websocket_connection()  # Reestablish the WebSocket connection
            if ws and ws.connected:
                ws.send(json.dumps(payload))
                print("Coordinates sent successfully after reestablishing connection")
            else:
                print("Failed to send coordinates. WebSocket connection unavailable.")
    except websocket.WebSocketException as err:
        print("WebSocket error:", err)
    except Exception as err:
        print("Error sending coordinates:", err)


def flatten_maze(image):
    # Define the destination points for the perspective transform
    dest_points = np.array([(0, 0), (800, 0), (800, 800), (0, 800)], dtype=np.float32)

    src_points = np.array(points, dtype=np.float32)
    matrix = cv2.getPerspectiveTransform(src_points, dest_points)

    warped_image = cv2.warpPerspective(image, matrix, (800, 800))

    return warped_image


# Keep a running average of the last 5 coordinates
coordinates_buffer = []


def detect_red(image):
    # Apply Gaussian blur
    blurred = cv2.GaussianBlur(image, (5, 5), 0)

    hsv = cv2.cvtColor(blurred, cv2.COLOR_BGR2HSV)

    lower_red = np.array([0, 100, 100])
    upper_red = np.array([10, 255, 255])

    mask1 = cv2.inRange(hsv, lower_red, upper_red)

    lower_red = np.array([170, 100, 100])
    upper_red = np.array([180, 255, 255])

    mask2 = cv2.inRange(hsv, lower_red, upper_red)

    mask = mask1 + mask2

    # Apply dilation and erosion
    mask = cv2.dilate(mask, None, iterations=2)
    mask = cv2.erode(mask, None, iterations=1)

    res = cv2.bitwise_and(image, image, mask=mask)

    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    largest_contour = max(contours, key=cv2.contourArea) if contours else None

    coordinates = []

    if largest_contour is not None:
        M = cv2.moments(largest_contour)
        if M["m00"] != 0:
            cX = int(M["m10"] / M["m00"])
            cY = int(M["m01"] / M["m00"])
            coordinates.append((cX, cY))

    if coordinates:
        x, y = coordinates[0]
        x, y = transform_coordinates(x, y)

        # Update the coordinates buffer
        coordinates_buffer.append((x, y))
        if len(coordinates_buffer) > 5:
            coordinates_buffer.pop(0)

        # Calculate the average coordinates
        avg_x = int(
            sum(coord[0] for coord in coordinates_buffer) / len(coordinates_buffer)
        )
        avg_y = (
            int(sum(coord[1] for coord in coordinates_buffer) / len(coordinates_buffer))
            - 1
        )

        global sent_coordinates
        if sent_coordinates is not None and sent_coordinates == (avg_x, avg_y):
            return res, coordinates
        sent_coordinates = (avg_x, avg_y)
        send_coordinates(avg_x, avg_y)

    return res, coordinates


def main():
    establish_websocket_connection()

    cap = cv2.VideoCapture(0)

    if not cap.isOpened():
        print("Error: Could not open webcam")
        exit()

    while True:
        ret, frame = cap.read()

        if not ret:
            print("Error reading frame.")
            break

        flattened_maze = flatten_maze(frame)

        if flattened_maze is None:
            print("Exiting without selecting points.")
            break

        red_objects, red_coordinates = detect_red(flattened_maze)

        for coord in red_coordinates:
            cv2.circle(flattened_maze, coord, 5, (0, 0, 255), -1)

        cv2.imshow("Webcam", flattened_maze)

        key = cv2.waitKey(1) & 0xFF
        if key == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()

    if ws and ws.connected:
        ws.close()
        print("WebSocket connection closed")


if __name__ == "__main__":
    main()
