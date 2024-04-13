import cv2
import numpy as np
import json
import websocket

SERVER_URL = "ws://localhost:3002/ws_endpoint"
ws = None  # Global variable to hold the WebSocket connection

# top-left, top-right, bottom-right, bottom-left
points = [
    (1405, 989),
    (232, 850),
    (601, 235),
    (1274, 333),
]


def establish_websocket_connection():
    global ws
    try:
        # Establish a WebSocket connection if not already established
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
        # Create a JSON payload with the coordinates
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

    # Calculate perspective transform matrix
    src_points = np.array(points, dtype=np.float32)
    matrix = cv2.getPerspectiveTransform(src_points, dest_points)

    # Warp the image using the perspective transform
    warped_image = cv2.warpPerspective(image, matrix, (800, 800))

    return warped_image


def detect_red(image):
    # Convert BGR to HSV
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)

    # Define range of red color in HSV
    lower_red = np.array([0, 100, 100])
    upper_red = np.array([10, 255, 255])

    # Threshold the HSV image to get only red colors
    mask1 = cv2.inRange(hsv, lower_red, upper_red)

    # Define range of red color in HSV (this range wraps around the color spectrum)
    lower_red = np.array([170, 100, 100])
    upper_red = np.array([180, 255, 255])

    # Threshold the HSV image to get only red colors
    mask2 = cv2.inRange(hsv, lower_red, upper_red)

    # Combine masks
    mask = mask1 + mask2

    # Bitwise-AND mask and original image
    res = cv2.bitwise_and(image, image, mask=mask)

    # Find contours
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    # List to store coordinates
    coordinates = []

    for contour in contours:
        # Calculate centroid of the contour
        M = cv2.moments(contour)
        if M["m00"] != 0:
            cX = int(M["m10"] / M["m00"])
            cY = int(M["m01"] / M["m00"])
            coordinates.append((cX, cY))

    if coordinates:
        x, y = coordinates[0]
        send_coordinates(x, y)

    return res, coordinates


def main():
    # Establish the WebSocket connection
    establish_websocket_connection()

    # Create a VideoCapture object to capture video from the camera
    cap = cv2.VideoCapture(0)

    # Check if the webcam is opened successfully
    if not cap.isOpened():
        print("Error: Could not open webcam")
        exit()

    while True:
        # Capture frame-by-frame
        ret, frame = cap.read()

        if not ret:
            print("Error reading frame.")
            break

        flattened_maze = flatten_maze(frame)

        if flattened_maze is None:
            print("Exiting without selecting points.")
            break

        # Detect red objects and get coordinates
        red_objects, red_coordinates = detect_red(flattened_maze)

        # Draw red object coordinates on the frame
        for coord in red_coordinates:
            cv2.circle(flattened_maze, coord, 5, (0, 0, 255), -1)

        print("red_coordinates = ", red_coordinates)

        cv2.imshow("Webcam", flattened_maze)

        # Check for key press
        key = cv2.waitKey(1) & 0xFF
        if key == ord("q"):
            break

    # Release the VideoCapture object and close all windows
    cap.release()
    cv2.destroyAllWindows()

    # Close the WebSocket connection
    if ws and ws.connected:
        ws.close()
        print("WebSocket connection closed")


if __name__ == "__main__":
    main()
