import time

def pid_controller(setpoint, pv, kp, ki, kd, previous_error, integral, dt):
    error = setpoint - pv
    integral += error * dt
    derivative = (error - previous_error) / dt
    control = kp * error + ki * integral + kd * derivative
    return control, error, integral

setpoint = 100  # Desired setpoint
pv = 0  # Initial process variable
kp = 3.5  # Proportional gain
ki = 0.1  # Integral gain
kd = 0.05  # Derivative gain
previous_error = 0
integral = 0
dt = 0.1  # Time step
pv_values = []
for i in range(100):  # Simulate for 100 time steps
    control, error, integral = pid_controller(setpoint, pv, kp, ki, kd, previous_error, integral, dt)
    pv += control * dt  # Update process variable based on control output (simplified)
    previous_error = error

    pv_values.append(pv)

    time.sleep(dt)

for i in pv_values:
    print(i)
