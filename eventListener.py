# eventListener.py
import Jetson.GPIO as GPIO
import time, signal, sys

PIN = 16  # BOARD numbering
shared = None  # Will be assigned by main()

def cleanup(*_):
    GPIO.cleanup()
    print("\nGPIO cleaned up.")
    sys.exit(0)

def on_press(channel):
    global shared
    print("Button press detected (falling edge)")
    shared["key"] = "n"  # signal to main loop

def start_listener(shared_dict):
    global shared
    shared = shared_dict

    GPIO.setmode(GPIO.BOARD)
    GPIO.setup(PIN, GPIO.IN)  # External pull-up recommended
    GPIO.add_event_detect(PIN, GPIO.FALLING, callback=on_press, bouncetime=300)

    signal.signal(signal.SIGINT, cleanup)
    signal.signal(signal.SIGTERM, cleanup)

    print("Listening for GPIO events (Pin 16)...")
    try:
        while True:
            time.sleep(0.1)  # keep process alive
    except KeyboardInterrupt:
        cleanup()
