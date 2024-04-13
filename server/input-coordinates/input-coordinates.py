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


def mainInput():
    # Establish the WebSocket connection
    establish_websocket_connection()

    # Main loop to capture and display images
    while True:
        input_coordinates()


if __name__ == "__main__":
    mainInput()
