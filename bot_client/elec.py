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

speed = 0.1  # 0-1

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

        self.DIR_to_TOF = {"N": 0, "S": 1, "E": 2, "W": 3}

    def tcaselect(self, i):
        if i > 7:
            return
        self.bus.write_byte(self.TCAADDR, 1 << i)

    def motor_fwd(direction):
        print(f"Moving {direction} at {speed} speed")
        if direction == "N":
            ESC2_M1_pwm.ChangeDutyCycle(2.5 * speed + 7.5)
            ESC2_M2_pwm.ChangeDutyCycle(7.5)
            ESC1_M1_pwm.ChangeDutyCycle(0)
            ESC1_M2_pwm.ChangeDutyCycle(0)
        elif direction == "S":
            ESC2_M1_pwm.ChangeDutyCycle(-2.5 * speed + 7.5)
            ESC2_M2_pwm.ChangeDutyCycle(7.5)
            ESC1_M1_pwm.ChangeDutyCycle(0)
            ESC1_M2_pwm.ChangeDutyCycle(0)
        elif direction == "E":
            ESC1_M1_pwm.ChangeDutyCycle(2.5 * speed + 7.5)
            ESC1_M2_pwm.ChangeDutyCycle(7.5)
            ESC2_M1_pwm.ChangeDutyCycle(0)
            ESC2_M2_pwm.ChangeDutyCycle(0)
        elif direction == "W":
            ESC1_M1_pwm.ChangeDutyCycle(-2.5 * speed + 7.5)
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
            ESC1_M1_pwm.ChangeDutyCycle(7.5)
            ESC1_M2_pwm.ChangeDutyCycle(8.75)
            ESC2_M1_pwm.ChangeDutyCycle(7.5)
            ESC2_M2_pwm.ChangeDutyCycle(8.75)
        else:
            print("Rotating CCW")
            ESC1_M1_pwm.ChangeDutyCycle(7.5)
            ESC1_M2_pwm.ChangeDutyCycle(6.25)
            ESC2_M1_pwm.ChangeDutyCycle(7.5)
            ESC2_M2_pwm.ChangeDutyCycle(6.25)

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

    def set_orientation(self):
        self.imu.get_bearing_raw()

    def check_orientation(self, target):
        diff = target - self.imu.get_bearing_raw()
        while abs(diff) > 0.05 * target:
            self.motor_spin(diff)
            diff = target - self.imu.get_bearing_raw()

    def check_motors_moving(self):
        try:
            if (
                ESC1_M1_pwm.dutyCycle == 0
                and ESC1_M2_pwm.duty_cycle == 0
                and ESC2_M1_pwm.duty_cycle == 0
                and ESC2_M2_pwm.duty_cycle == 0
            ):
                return False
            return True
        except Exception as e:
            # print(f"Error in check motors moving: {e}")
            return False

    def check_motors_direction(self):
        # Get the duty cycles of the PWM signals
        duty_cycle_ESC1_M1 = ESC1_M1_pwm.duty_cycle
        duty_cycle_ESC1_M2 = ESC1_M2_pwm.duty_cycle
        duty_cycle_ESC2_M1 = ESC2_M1_pwm.duty_cycle
        duty_cycle_ESC2_M2 = ESC2_M2_pwm.duty_cycle

        # Check if both motors are stationary
        if (
            duty_cycle_ESC1_M1 == 0
            and duty_cycle_ESC1_M2 == 0
            and duty_cycle_ESC2_M1 == 0
            and duty_cycle_ESC2_M2 == 0
        ):
            return "X"

        # Check for forward movement
        elif (duty_cycle_ESC1_M1 == 0 and duty_cycle_ESC1_M2 == 0) and (
            duty_cycle_ESC2_M1 > 7.5 and duty_cycle_ESC2_M2 == 7.5
        ):
            return "N"

        # Check for backward movement
        elif (duty_cycle_ESC1_M1 == 0 and duty_cycle_ESC1_M2 == 0) and (
            duty_cycle_ESC2_M1 < 7.5 and duty_cycle_ESC2_M2 == 7.5
        ):
            return "S"

        # Check for left movement
        elif (duty_cycle_ESC1_M1 > 7.5 and duty_cycle_ESC1_M2 == 7.5) and (
            duty_cycle_ESC2_M1 == 0 and duty_cycle_ESC2_M2 == 0
        ):
            return "W"

        # Check for right movement
        elif (duty_cycle_ESC1_M1 < 7.5 and duty_cycle_ESC1_M2 == 7.5) and (
            duty_cycle_ESC2_M1 == 0 and duty_cycle_ESC2_M2 == 0
        ):
            return "E"

        # check for rotation
        else:
            return "X"

    def sensor_check(self):
        try:
            # first we have to set the orientation of the IMU
            self.set_orientation()
        except Exception as e:
            print(f"Error in setting orientation: {e}")

        # Now we will enter a forever loop to continously check for imu+tof
        while True:
            try:
                # first we check if motors are moving or not
                if self.check_motors_moving():
                    print("Motors are moving")
                    # Now we have to find in which direction the motors are moving
                    motor_direction = self.check_motors_direction()
                    print(f"Motors are moving in {motor_direction} direction")
                    # Now we make sure we stop the motors if its too close
                    if self.get_free_space(motor_direction) < 20:
                        self.motor_fwd("X")
                else:
                    # print("Motors are not moving")
                    time.sleep(1)
            except Exception as e:
                print(f"Error in sensor_check: {e}")
                time.sleep(1)
