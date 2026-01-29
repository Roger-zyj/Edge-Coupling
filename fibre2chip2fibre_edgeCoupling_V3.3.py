import time
from datetime import datetime
import numpy as np
import pickle
from pyThorlabsPM100x.driver import ThorlabsPM100x
from piezo_class_V5 import MDT693B

# Here, I implement gradient ascent with automatic convergence check.
# V3.3 should be the most efficient one yet. And I don't see any compromise on quality.
# Takes about 12.5 sec for 10 iterations.

# With no learning rate, no jitter, no momentum, no "proportion control".

def valid_position(LxVolt, LyVolt, LzVolt, RxVolt, RyVolt, RzVolt):
    # For now, I assume center is 37.5V, I leave 2.5V margin on either side.
    bool_valid_pos = True
    if LxVolt>72.5 or LxVolt<2.5:
        bool_valid_pos = False
    if LyVolt>72.5 or LyVolt<2.5:
        bool_valid_pos = False
    if LzVolt>72.5 or LzVolt<2.5:
        bool_valid_pos = False
    if RxVolt>72.5 or RxVolt<2.5:
        bool_valid_pos = False
    if RyVolt>72.5 or RyVolt<2.5:
        bool_valid_pos = False
    if RzVolt>72.5 or RzVolt<2.5:
        bool_valid_pos = False
    return bool_valid_pos
    
def gradient_ascent_2piezo(piezoL, piezoR, powermeter, curr_pos, delta_size=0.25):
    """ With no learning rate, no jitter, no momentum, no "proportion control".
        update_size is for updating the position.
        delta_size is for calculating gradient. """
    update_size = (delta_size**2 * 6 )**(0.5)
    curr_power = powermeter.power[0]
    # print(curr_power)
    curr_grad = np.zeros(curr_pos.shape)
    axis = {0:"x", 1:"y", 2:"z"}

    # get normalised grad vector:
    #   piezoL:
    for idx in range(3):
        delta = np.zeros((3,))
        delta[idx] = delta_size
        
        piezoL.set_voltage_xyz(*(curr_pos[0:3] + delta))
        next_power = powermeter.power[0]
        # print(power)
        curr_grad[idx] = (next_power - curr_power) / (delta_size)

    #   piezoR
    for idx in range(3):
        delta = np.zeros((3,))
        delta[idx] = delta_size

        piezoR.set_voltage_xyz(*(curr_pos[3:] + delta))
        next_power = powermeter.power[0]
        # print(power)
        curr_grad[3+idx] = (next_power - curr_power) / (delta_size)

    norm = np.linalg.norm(curr_grad)
    if norm == 0:
        print("gradient is exactly zero!!")
        return curr_pos
    else:
        curr_grad_normed = curr_grad / norm
    # print(f"curr_grad_normed: {curr_grad_normed}")

    # Update piezoL and piezoR positions
    next_pos = curr_pos + update_size*curr_grad_normed
    if valid_position(*next_pos):
        piezoL.set_voltage_xyz(*next_pos[0:3], sleep=False)
        piezoR.set_voltage_xyz(*next_pos[3:], sleep=False)
        time.sleep(0.1)
        # print(next_pos)
        return next_pos
    else:
        print("next_pos invalid")
        return curr_pos

class ConvergenceDetector:
    def __init__(self, tolerance=0.001, patience=10):
        """
        Args:
            tolerance (float): Minimum change in power to qualify as an improvement.
            patience (int): How many iterations to wait for improvement before stopping.
        """
        self.tolerance = tolerance
        self.patience = patience
        self.counter = 0
        self.best_power = 0  # The highest power recorded so far. For initialisation, we take it to be 0.
        self.early_stop = False

    def update_and_check(self, current_power):
        """
        Checks if gradient ascent should stop.
        Returns True if it should stop, False otherwise.
        This function works by comparing the latest power with the history of power
        and sees if there has been no improvement for the past <self.patience> iterations.
        """
        print(f"current_power: {current_power}")
        print(f"self.best_power: {self.best_power}")

        # Case 1: Improvement
        if current_power > self.best_power:
            self.counter = 0 # Reset patience counter
            self.best_power = current_power
            return False

        # Case 2: No improvement
        else:
            self.counter += 1
            if self.counter >= self.patience:
                return True # Stop trigger
            return False
        









try:
    # Connect Powermeter
    powermeter = ThorlabsPM100x()
    available_devices = powermeter.list_devices()
    time.sleep(0.1)
    print(available_devices)
    powermeter.connect_device(device_addr = available_devices[0][0])
    time.sleep(0.1)

    # Connect Piezo
    piezoL = MDT693B(port='/dev/ttyACM1')
    piezoR = MDT693B(port='/dev/ttyACM2')
    piezoL.connect()
    piezoR.connect()
    print(f"piezoL connected to: {piezoL.get_id()}")
    print(f"piezoR connected to: {piezoR.get_id()}")
    time.sleep(0.1)



    # Feedback Loop
    while True:
        userInput = input("(xVoltL, yVoltL, zVoltL, xVoltR, yVoltR, zVoltR): ")



        if userInput == "break":
            break



        elif userInput == "":
            pass



        elif userInput == "ascent converge":
            delta_size = float(input(f"delta_size: "))
            path_hist = [np.array(piezoL.get_voltage_xyz() + piezoR.get_voltage_xyz())]
            power_hist = [powermeter.power[0]]
            convergence_detector = ConvergenceDetector(tolerance=0.01, patience=10)

            while True:
                path_hist.append(gradient_ascent_2piezo(piezoL, piezoR, powermeter, path_hist[-1], delta_size=delta_size))
                power_hist.append(powermeter.power[0])
                print(path_hist[-1])
                print(power_hist[-1])
                if convergence_detector.update_and_check(power_hist[-1]):
                    print("convergence detected!" + "-"*200)
                    break
                print()

            print(path_hist)
            print(power_hist)



        elif userInput == "ascent for":
            num_iter = int(input("num_iter: "))
            delta_size = float(input(f"delta_size: "))
            curr_pos = np.array(piezoL.get_voltage_xyz() + piezoR.get_voltage_xyz())
            starttime = time.time()
            for iter in range(num_iter):
                curr_pos = gradient_ascent_2piezo(piezoL, piezoR, powermeter, curr_pos, delta_size=delta_size)
                print(powermeter.power[0])

            print(f"time taken: {time.time() - starttime}")


        else:
            xVoltL, yVoltL, zVoltL, xVoltR, yVoltR, zVoltR = [float(axisVolt) for axisVolt in userInput.split(",")]
            piezoL.set_voltage_xyz(xVoltL, yVoltL, zVoltL)
            piezoR.set_voltage_xyz(xVoltR, yVoltR, zVoltR)
            time.sleep(0.1)



        print(f"power: {powermeter.power}")
        print(f"piezo: {piezoL.get_voltage_xyz() + piezoR.get_voltage_xyz()}")
        print()
        
finally:
    print("closing ports")
    powermeter.disconnect_device() # type: ignore
    time.sleep(0.5)
    piezoL.close() # type: ignore
    piezoR.close() # type: ignore
    time.sleep(0.5)
    print("ports closed")