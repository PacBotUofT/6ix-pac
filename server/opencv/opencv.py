import cv2
import numpy as np
import requests
import json
import websocket

SERVER_URL = "ws://localhost:3002/ws_endpoint"
ws = None  # Global variable to hold the WebSocket connection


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


def input_coordinates():
    global ws
    try:
        # Create a JSON payload with the coordinates
        a = int(input("Enter x coordinate: "))
        b = int(input("Enter y coordinate: "))

        payload = {"x": a, "y": b}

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


def find_flag(frame):
    # Convert the frame to HSV color space
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

    # Define the range of RED color in HSV
    lower_red1 = np.array([0, 100, 100])
    upper_red1 = np.array([10, 255, 255])
    lower_red2 = np.array([160, 100, 100])
    upper_red2 = np.array([179, 255, 255])

    # Threshold the HSV image to get RED color regions
    mask_red1 = cv2.inRange(hsv, lower_red1, upper_red1)
    mask_red2 = cv2.inRange(hsv, lower_red2, upper_red2)
    mask_red = cv2.bitwise_or(mask_red1, mask_red2)

    # Apply morphological operations to clean up the mask
    kernel = np.ones((5, 5), np.uint8)
    mask_red = cv2.morphologyEx(mask_red, cv2.MORPH_CLOSE, kernel)
    mask_red = cv2.morphologyEx(mask_red, cv2.MORPH_OPEN, kernel)

    # Find contours in the mask
    contours, _ = cv2.findContours(mask_red, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    # Check if any contour is found
    if contours:
        # Get the largest contour (assumed to be the entire red flag)
        largest_contour = max(contours, key=cv2.contourArea)

        # Get the bounding box of the contour
        x, y, w, h = cv2.boundingRect(largest_contour)

        # Calculate the center of the flag
        flag_center_x = x + w // 2
        flag_center_y = y + h // 2

        # Send the coordinates to the server
        send_coordinates(flag_center_x, flag_center_y)

        # Draw a rectangle around the flag
        cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)

        # Return the coordinates of the flag center
        return flag_center_x, flag_center_y

    # If red flag not found, return None
    return None


def main():
    # Establish the WebSocket connection
    establish_websocket_connection()

    # Open the webcam
    cap = cv2.VideoCapture(0)

    # Check if the webcam is opened successfully
    if not cap.isOpened():
        print("Error: Could not open webcam")
        return

    # Main loop to capture and display images
    while True:
        # Capture frame-by-frame
        ret, frame = cap.read()

        # Find yellow paper and get its coordinates
        yellow_paper_coords = find_flag(frame)

        # Display the captured frame
        cv2.imshow("Webcam", frame)

        # Check for key press
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

        # if yellow_paper_coords is not None:
        #     print("Yellow paper coordinates: ", yellow_paper_coords)

    # Release the webcam and close all OpenCV windows
    cap.release()
    cv2.destroyAllWindows()

    # Close the WebSocket connection
    if ws and ws.connected:
        ws.close()
        print("WebSocket connection closed")


def mainInput():
    # Establish the WebSocket connection
    establish_websocket_connection()

    # Main loop to capture and display images
    while True:
        input_coordinates()


if __name__ == "__main__":
    main()  # Uncomment this line to run the main function (OpenCV)
    # mainInput()
