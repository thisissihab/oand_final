import serial
import time
import re

# ------------------------------
# Initialize serial connection
# ------------------------------
def init_serial(port='/dev/ttyACM0', baud=9600, timeout=1):
    """Initialize serial connection with Arduino."""
    try:
        ser = serial.Serial(port, baud, timeout=timeout)
        time.sleep(2)  # Allow Arduino reset
        print(f"[Serial] Connected to {port} at {baud} baud.")
        return ser
    except serial.SerialException as e:
        print(f"[Serial] Error: {e}")
        return None


# ------------------------------
# Send command and parse response
# ------------------------------
def send_command(cmd, ser):
    """Send a command string to Arduino and return its numeric response (int)."""
    if ser is None:
        print("[Serial] No serial connection available.")
        return None

    try:
        ser.write((cmd + '\n').encode())
        time.sleep(0.15)  # small delay for Arduino response
        response = ser.readline().decode('utf-8', errors='ignore').strip()

        if response:
            print(f"[Serial] Arduino → {response}")

            # Extract the first numeric value (e.g., handles "Distance: 193.6 cm")
            match = re.search(r"[-+]?\d*\.?\d+", response)
            if match:
                try:
                    value = float(match.group())
                    return int(round(value))  # return as integer
                except ValueError:
                    return None
        else:
            print("[Serial] No response received.")
            return None

    except serial.SerialException as e:
        print(f"[Serial] Communication error: {e}")
        return None


# ------------------------------
# Graceful close
# ------------------------------
def close_serial(ser):
    """Close serial connection safely."""
    if ser and ser.is_open:
        ser.close()
        print("[Serial] Connection closed.")

