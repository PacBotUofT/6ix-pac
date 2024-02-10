from gpiozero import Motor, RotaryEncoder
from time import sleep
#from altimu10v5.lis3mdl import LIS3MDL

#IMU sensor calibration
#lis3mdl = LIS3MDL()
#lis3mdl.enable

#define rotations
#clockwise=0
#anticlockwise=1


# Motor driver connections
motorN = Motor(forward=17, backward=27)
motorE = Motor(forward=10, backward=9)
motorS = Motor(forward=0, backward=5)
motorW = Motor(forward=13, backward=19)

# Quadrature encoder connections
encoderN = RotaryEncoder(14, 15, max_steps=25000, wrap=True)
encoderE = RotaryEncoder(23, 24, max_steps=25000, wrap=True)
encoderS = RotaryEncoder(1, 12, max_steps=25000, wrap=True)
encoderW = RotaryEncoder(16, 20, max_steps=25000, wrap=True)

wheel_diameter = 1.850394
wheel_circumf = 3.141593 * wheel_diameter
steps_per_rev = 10
steps_per_block = (7 * steps_per_rev) / wheel_circumf
