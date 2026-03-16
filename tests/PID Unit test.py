from gpiozero import Motor, RotaryEncoder
from simple_pid import PID
from time import sleep

# Motors
motors = [
    Motor(5, 6, pwm=True),
    Motor(8, 7, pwm=True),
    Motor(16, 20, pwm=True),
    Motor(21, 26, pwm=True)
]

# Encoders
encoders = [
    RotaryEncoder(32, 33, max_steps=0),
    RotaryEncoder(8, 10, max_steps=0),
    RotaryEncoder(12, 35, max_steps=0),
    RotaryEncoder(18, 22, max_steps=0)
]

# PID controllers (one per motor)
# For now I'll just set the setpoint to 200 steps/s, idk what the numbers are supposed to be lol
pids = [
    PID(1, 0.1, 0.05, setpoint=200),
    PID(1, 0.1, 0.05, setpoint=200),
    PID(1, 0.1, 0.05, setpoint=200),
    PID(1, 0.1, 0.05, setpoint=200)
]

# limit output to motor PWM range, upper and lower limits based on gpiozero documentation
for pid in pids:
    pid.output_limits = (-1, 1)

# For memory
prev_steps = [0,0,0,0]

dt = 0.1 # Frequency of updates, idk the value for this either, should probably match the updates received from the encoders?? 

while True:
    # For each motor
    for i in range(4):

        steps = encoders[i].steps
        speed = (steps - prev_steps[i]) / dt
        prev_steps[i] = steps

        # Calculate new control value
        control = pids[i](speed)

        if control >= 0:
            motors[i].forward(control)
        else:
            motors[i].backward(-control)

    sleep(dt)