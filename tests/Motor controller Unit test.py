from gpiozero import Motor
from time import sleep
from simple_pid import PID

# idk which motor driver we're using yet, either using bi-directional motor driver circuit(motor) or Phase/Enable motor driver circuit(phaseenablemotor.
# https://gpiozero.readthedocs.io/en/stable/api_output.html#motor
# https://gpiozero.readthedocs.io/en/stable/api_output.html#phaseenablemotor
# For now I'll just test the motor one, but we can just switch to phaseenablemotor if we need to later.

# Gonna test by moving motor forward for 20 seconds with 0.5 speed, then backward for 20 seconds, then stop
motors = [
    Motor(5, 6),
    Motor(8, 7),
    Motor(16, 20),
    Motor(21, 26)
]

# forward
for m in motors:
    m.forward(0.5)

sleep(20)

# backward
for m in motors:
    m.backward(0.5)

sleep(20)

# stop
for m in motors:
    m.stop()
    
'''
# PID??? Try this later lol 
# Code from https://simple-pid.readthedocs.io/en/latest/user_guide.html

pid = PID(1, 0.1, 0.05, setpoint=1) # Set the PID controller with Kp=1, Ki=0.1, Kd=0.05 and a setpoint of 1

# Assume we have a system we want to control in controlled_system
v = controlled_system.update(0) 

while True:
    # Compute new output from the PID according to the systems current value
    control = pid(v)

    # Feed the PID output to the system and get its current value
    v = controlled_system.update(control)
'''
