import cv2
import numpy as np


def find_yellow_paper(frame):
    # Convert the frame to HSV color space
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

    # Define the range of yellow color in HSV
    lower_yellow = np.array([20, 100, 100])
    upper_yellow = np.array([30, 255, 255])

    # Threshold the HSV image to get only yellow colors
    mask = cv2.inRange(hsv, lower_yellow, upper_yellow)

    # Find contours in the mask
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    # Check if any contour is found
    if contours:
        # Get the largest contour (assuming the yellow paper is the largest yellow area)
        largest_contour = max(contours, key=cv2.contourArea)

        # Get the bounding box of the contour
        x, y, w, h = cv2.boundingRect(largest_contour)

        # Draw a rectangle around the yellow paper
        cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)

        # Return the coordinates of the yellow paper
        return x, y, x + w, y + h

    return None


def main():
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
        yellow_paper_coords = find_yellow_paper(frame)

        # Display the captured frame
        cv2.imshow("Webcam", frame)

        # Check for key press
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

        print(yellow_paper_coords)

    # Release the webcam and close all OpenCV windows
    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
