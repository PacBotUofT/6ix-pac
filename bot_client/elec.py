import smbus
import board
import busio
import RPi.GPIO as GPIO
import py_lis3mdl
import time
import adafruit_vl53l0x


ESC1_M1 = 17
ESC1_M2 = 27
ESC2_M1 = 22
ESC2_M2 = 10

GPIO.setmode(GPIO.BCM)

GPIO.setup(ESC1_M1, GPIO.OUT)
GPIO.setup(ESC1_M2, GPIO.OUT)
GPIO.setup(ESC2_M1, GPIO.OUT)
GPIO.setup(ESC2_M2, GPIO.OUT)

ESC1_M1_pwm = GPIO.PWM(ESC1_M1, 50)
ESC1_M2_pwm = GPIO.PWM(ESC1_M2, 50)
ESC2_M1_pwm = GPIO.PWM(ESC2_M1, 50)
ESC2_M2_pwm = GPIO.PWM(ESC2_M2, 50)

ESC1_M1_pwm.start(0)
ESC1_M2_pwm.start(0)
ESC2_M1_pwm.start(0)
ESC2_M2_pwm.start(0)

min_distance = 50

class RobotControl:
    def __init__(self):
        self.bus = smbus.SMBus(1)
        self.TCAADDR = 0x70
        self.i2c = busio.I2C(board.SCL, board.SDA)
        self.TOF = None
        self.tcaselect(4)
        self.imu = py_lis3mdl.LIS3MDL()
        self.imu.mode_continuous()
        self.prev_direction = "X"
        self.target_orientation = 0
        self.speed = 0.1

        self.DIR_to_TOF = {"N": 0, "S": 1, "E": 2, "W": 3}

    def tcaselect(self, i):
        if i > 7:
            return
        self.bus.write_byte(self.TCAADDR, 1 << i)

    def motor_fwd(self,direction):
        print(f"Moving {direction} at {self.speed} speed")
        if direction == "N":
            ESC2_M1_pwm.ChangeDutyCycle(2.5 * self.speed + 7.5)
            ESC2_M2_pwm.ChangeDutyCycle(7.5)
            ESC1_M1_pwm.ChangeDutyCycle(0)
            ESC1_M2_pwm.ChangeDutyCycle(0)
        elif direction == "S":
            ESC2_M1_pwm.ChangeDutyCycle(-2.5 * self.speed + 7.5)
            ESC2_M2_pwm.ChangeDutyCycle(7.5)
            ESC1_M1_pwm.ChangeDutyCycle(0)
            ESC1_M2_pwm.ChangeDutyCycle(0)
        elif direction == "E":
            ESC1_M1_pwm.ChangeDutyCycle(2.5 * self.speed + 7.5)
            ESC1_M2_pwm.ChangeDutyCycle(7.5)
            ESC2_M1_pwm.ChangeDutyCycle(0)
            ESC2_M2_pwm.ChangeDutyCycle(0)
        elif direction == "W":
            ESC1_M1_pwm.ChangeDutyCycle(-2.5 * self.speed + 7.5)
            ESC1_M2_pwm.ChangeDutyCycle(7.5)
            ESC2_M1_pwm.ChangeDutyCycle(0)
            ESC2_M2_pwm.ChangeDutyCycle(0)
        elif direction == "X":
            ESC1_M1_pwm.ChangeDutyCycle(0)
            ESC1_M2_pwm.ChangeDutyCycle(0)
            ESC2_M1_pwm.ChangeDutyCycle(0)
            ESC2_M2_pwm.ChangeDutyCycle(0)

    def motor_spin(self, difference):
        if difference > 0:
            print("Rotating CW")
            ESC1_M1_pwm.ChangeDutyCycle(7)
            ESC1_M2_pwm.ChangeDutyCycle(7.75)
            ESC2_M1_pwm.ChangeDutyCycle(7)
            ESC2_M2_pwm.ChangeDutyCycle(7.75)
        else:
            print("Rotating CCW")
            ESC1_M1_pwm.ChangeDutyCycle(7)
            ESC1_M2_pwm.ChangeDutyCycle(7.25)
            ESC2_M1_pwm.ChangeDutyCycle(7)
            ESC2_M2_pwm.ChangeDutyCycle(7.25)

    #returns distance from a particular TOF sensor
    def get_distance(self, direction):
        if self.prev_direction != direction:
            self.tcaselect(self.DIR_to_TOF[direction])
            self.prev_direction = direction
        self.TOF = adafruit_vl53l0x.VL53L0X(self.i2c)
        return self.TOF.range

    def get_free_space(self, direction):
        distance = self.get_distance(direction)
        return distance - min_distance

    def move_robot(self, direction):
        # self.check_orientation(0)
        if self.get_free_space(direction) > 50:
            self.motor_fwd(direction, 100)
        # elif 0 < self.get_free_space(direction) < 50:
        #     self.motor_fwd(direction, self.get_free_space(direction) / 50)
        else:
            self.motor_fwd("X", 0)
        #We will also check side distances
        self.check_side_distance()

    def set_orientation(self):
        self.target_orientation = self.imu.get_bearing_raw()

    def check_orientation(self):
        diff = self.target_orientation - self.imu.get_bearing_raw()
        if abs(diff) > 0.05 * self.target_orientation:
            self.motor_spin(diff)

    def check_side_distance(self):
        # Here we will look at the side distances and decide if we need to move away from the wall
        # we will use prev_direction to check that
        side_distances = {
            "N": self.get_free_space("N"),
            "S": self.get_free_space("S"),
            "E": self.get_free_space("E"),
            "W": self.get_free_space("W"),
        }
        #If any of the distances is less than 50, we will move in opposite direction
        #we will loop through all of the distances and check if any of them is less than 50, except the prev_direction
        for direction, distance in side_distances.items():
            if distance < 50 and direction != self.prev_direction:
                # we will move in the opposite direction
                if direction == "N":
                    self.motor_fwd("S", self.speed)
                elif direction == "S":
                    self.motor_fwd("N", self.speed)
                elif direction == "E":
                    self.motor_fwd("W", self.speed)
                elif direction == "W":
                    self.motor_fwd("E", self.speed)
                # we will break the loop after moving in the opposite direction
                break


    def sensor_check(self):
        try:
            # first we have to set the orientation of the IMU
            self.set_orientation()
        except Exception as e:
            print(f"Error in setting orientation: {e}")

        # Now we will enter a forever loop to continously check for imu+tof
        while True:
            # we do an if statement to see if the game state is paused or not
            if DecisionModule.game_state == "paused":
                # if the game state is paused we will stop the motors
                self.motor_fwd("X")
            else:
                # I need to lock the motors here
                self.check_orientation()
        

