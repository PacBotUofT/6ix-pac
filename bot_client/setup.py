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

min_distance = 20
safe_distance = 50
distance_var = 0
target_orientation = 0
motor_speed = 0.5  # 0-1


def tcaselect(i):
    if i > 7:
        return
    bus.write_byte(TCAADDR, 1 << i)


bus = smbus.SMBus(10)  # Use bus 1 for Raspberry Pi 3
i2c = busio.I2C(44, 45)

TCAADDR = 0x70

tof_sensor = adafruit_vl53l0x.VL53L0X(i2c)
# Sensors are connected clockwise starting from north left
for i in range(4):
    tcaselect(i)
    time.sleep(0.2)  # Allow the sensor to power up

imu_sensor = py_lis3mdl.LIS3MDL()
imu_sensor.mode_continuous()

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
