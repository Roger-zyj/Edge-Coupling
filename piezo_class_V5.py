import time

import serial

# In V5, for set_voltage_xyz(), I only time.sleep(0.1) once after running all 3 set_voltage() commands.

class MDT693B:
    def __init__(self, port='/dev/ttyACM0', timeout=1):
        """
        Initializes the Piezo Controller connection.
        Default Linux port is usually /dev/ttyUSB0.
        """
        self.port = port
        self.timeout = timeout
        self.connection = None

    def connect(self):
        """Configures and opens the serial connection."""
        self.connection = serial.Serial(
            port=self.port,
            baudrate=115200,  # 115.2 kb/s [cite: 17]
            bytesize=serial.EIGHTBITS,  # 8 data bits [cite: 18]
            parity=serial.PARITY_NONE,  # No parity [cite: 19]
            stopbits=serial.STOPBITS_ONE, # 1 stop bit [cite: 20]
            timeout=self.timeout,
            xonxoff=False  # No flow control [cite: 21]
        )
        # Flush buffers to clear any power-up noise
        self.connection.reset_input_buffer()
        self.connection.reset_output_buffer()

    def _send(self, message):
        """Internal helper to send commands and handle the '>' prompt[cite: 26, 38]."""
        # All strings must be terminated by CR, LF, or both [cite: 26]
        full_command = f"{message}\r\n".encode('utf-8')
        self.connection.write(full_command)
        
        # The controller returns '>' when ready for the next command 
        # or '!' if the command was incorrect[cite: 54].
        response = self.connection.read_until(b'>').decode('utf-8').strip()
        
        if '!' in response:
            raise Exception(f"Controller error: {response}")
        return response

    def get_id(self):
        """Returns the product header and firmware version[cite: 45]."""
        return self._send("id?")

    def set_voltage(self, axis, voltage, sleep=True):
        """
        Sets the voltage for a specific axis (x, y, or z)[cite: 45].
        Example: set_voltage('x', 75.0)
        """
        command = f"{axis}voltage={voltage}" # [cite: 28, 45]
        if sleep:
            time.sleep(0.1)
        return self._send(command)
    
    def set_voltage_xyz(self, xVolt, yVolt, zVolt, sleep=True):
        """
        Sets the voltage for x, y, and z axis.
        Takes about 0.3+ sec to run. 
        """
        x_command = self._send(f"{"x"}voltage={xVolt}")
        y_command = self._send(f"{"y"}voltage={yVolt}")
        z_command = self._send(f"{"z"}voltage={zVolt}")
        if sleep:
            time.sleep(0.1)
        return (x_command, y_command, z_command)

    def get_voltage(self, axis):
        """Reads and returns the output voltage for the specified axis[cite: 45]."""
        response = self._send(f"{axis}voltage?") # [cite: 33, 45]
        # Clean the response to return just the numerical value
        return response.replace('>', '').strip()
    
    def get_voltage_xyz(self):
        """ Reads and returns the output voltage for x, y, and z axis.
        Takes about 0.06+ sec to run. 
            """
        x_response = float(self._send(f"{"x"}voltage?").replace('>', '').strip()[1:-1])
        y_response = float(self._send(f"{"y"}voltage?").replace('>', '').strip()[1:-1])
        z_response = float(self._send(f"{"z"}voltage?").replace('>', '').strip()[1:-1])
        # Clean the response to return just the numerical value
        return (x_response, y_response, z_response)

    def set_all_voltages(self, voltage):
        """Sets all outputs to the desired voltage simultaneously[cite: 45]."""
        return self._send(f"allvoltage {voltage}")

    def close(self):
        """Closes the serial port."""
        if self.connection and self.connection.is_open:
            self.connection.close()

# Example Usage:
if __name__ == "__main__":
    print("hello")
    piezo = MDT693B(port='/dev/ttyACM0')
    try:
        piezo.connect()
        print(f"Connected to: {piezo.get_id()}")
        
        # Set X axis to 10V
        piezo.set_voltage('x', 10)
        time.sleep(1)
        print(f"X Voltage: {piezo.get_voltage('x')}V")
        time.sleep(1)
        
    finally:
        piezo.close()
        time.sleep(3)