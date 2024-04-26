import smbus
import board
import busio
import py_lis3mdl
import time
import adafruit_vl53l0x
import pigpio


# Define GPIO pins
ESC1_M1 = 19
ESC1_M2 = 26
ESC2_M1 = 20
ESC2_M2 = 21


VL53L0X_REG_SYSTEM_MODE_GPIO1 = 0x11
VL53L0X_DISTANCE_MODE_SHORT = 0x02
# Manually set distance mode to short range


class RobotControl:
    def __init__(self):
        self.bus = smbus.SMBus(1)
        self.TCAADDR = 0x70
        self.i2c = busio.I2C(board.SCL, board.SDA)

        # Init TOF Sensors
        self.tcaselect(0)
        self.TOF = adafruit_vl53l0x.VL53L0X(self.i2c)
        self.TOF._write_u8(VL53L0X_REG_SYSTEM_MODE_GPIO1, VL53L0X_DISTANCE_MODE_SHORT)

        # Init IMU Sensor
        self.imu = py_lis3mdl.LIS3MDL()
        self.imu.mode_continuous()
        self.target_orientation = 0
        self.alpha = 0.9
        self.filter_value = None

        self.DIR_to_TOF = {"N": 0, "S": 1, "E": 2, "W": 3}
        self.speed = 0.2

        # Low Pass Filter

        self.init_pigpio()

    def init_pigpio(self):
        self.motor = pigpio.pi()
        # Setup GPIO pins as outputs
        self.motor.set_mode(ESC1_M1, pigpio.OUTPUT)
        self.motor.set_mode(ESC1_M2, pigpio.OUTPUT)
        self.motor.set_mode(ESC2_M1, pigpio.OUTPUT)
        self.motor.set_mode(ESC2_M2, pigpio.OUTPUT)

        # Initialize PWM
        self.motor.set_PWM_frequency(ESC1_M1, 50)  # 50 Hz frequency
        self.motor.set_PWM_frequency(ESC1_M2, 50)
        self.motor.set_PWM_frequency(ESC2_M1, 50)
        self.motor.set_PWM_frequency(ESC2_M2, 50)

        self.motor.set_PWM_range(ESC1_M1, 2000)  # Set PWM range to 0-100%
        self.motor.set_PWM_range(ESC1_M2, 2000)
        self.motor.set_PWM_range(ESC2_M1, 2000)
        self.motor.set_PWM_range(ESC2_M2, 2000)

        self.motor.set_PWM_dutycycle(ESC1_M1, 0)  # Initialize PWM at 0% duty cycle
        self.motor.set_PWM_dutycycle(ESC1_M2, 0)
        self.motor.set_PWM_dutycycle(ESC2_M1, 0)
        self.motor.set_PWM_dutycycle(ESC2_M2, 0)

    def tcaselect(self, i):
        if i > 7:
            return
        self.bus.write_byte(self.TCAADDR, 1 << i)

    def motor_fwd(self, direction):
        # print(f"Moving {direction} at {self.speed} speed")
        if direction == "N":
            self.motor.set_PWM_dutycycle(ESC2_M1, 50 * self.speed + 150)
            self.motor.set_PWM_dutycycle(ESC2_M2, 150)
            self.motor.set_PWM_dutycycle(ESC1_M1, 0)
            self.motor.set_PWM_dutycycle(ESC1_M2, 0)
        elif direction == "S":
            self.motor.set_PWM_dutycycle(ESC2_M1, -50 * self.speed + 150)
            self.motor.set_PWM_dutycycle(ESC2_M2, 150)
            self.motor.set_PWM_dutycycle(ESC1_M1, 0)
            self.motor.set_PWM_dutycycle(ESC1_M2, 0)
        elif direction == "E":
            self.motor.set_PWM_dutycycle(ESC1_M1, 50 * self.speed + 150)
            self.motor.set_PWM_dutycycle(ESC1_M2, 150)
            self.motor.set_PWM_dutycycle(ESC2_M1, 0)
            self.motor.set_PWM_dutycycle(ESC2_M2, 0)
        elif direction == "W":
            self.motor.set_PWM_dutycycle(ESC1_M1, -50 * self.speed + 150)
            self.motor.set_PWM_dutycycle(ESC1_M2, 150)
            self.motor.set_PWM_dutycycle(ESC2_M1, 0)
            self.motor.set_PWM_dutycycle(ESC2_M2, 0)
        elif direction == "X":
            self.motor.set_PWM_dutycycle(ESC1_M1, 0)
            self.motor.set_PWM_dutycycle(ESC1_M2, 0)
            self.motor.set_PWM_dutycycle(ESC2_M1, 0)
            self.motor.set_PWM_dutycycle(ESC2_M2, 0)

    def motor_spin(self, rotate):
        if rotate > 0:
            # print("Rotating CW")
            self.motor.set_PWM_dutycycle(ESC1_M1, 150)
            self.motor.set_PWM_dutycycle(ESC1_M2, 155)
            self.motor.set_PWM_dutycycle(ESC2_M1, 150)
            self.motor.set_PWM_dutycycle(ESC2_M2, 155)
        else:
            # print("Rotating CCW")
            self.motor.set_PWM_dutycycle(ESC1_M1, 150)
            self.motor.set_PWM_dutycycle(ESC1_M2, 140)
            self.motor.set_PWM_dutycycle(ESC2_M1, 150)
            self.motor.set_PWM_dutycycle(ESC2_M2, 140)

    def get_filtered_imu(self):
        new_value = self.imu.get_bearing_raw()
        if self.filtered_value is None:
            self.filtered_value = new_value
        else:
            self.filtered_value = (
                self.alpha * new_value + (1 - self.alpha) * self.filtered_value
            )

        return self.filtered_value

    # returns distance from a particular TOF sensor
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
        # We will also check side distances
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
        # If any of the distances is less than 50, we will move in opposite direction
        # we will loop through all of the distances and check if any of them is less than 50, except the prev_direction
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
