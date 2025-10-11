from multiprocessing import Process as P, Manager as M

import multiprocessing as mp
mp.set_start_method("spawn", force=True)

import platform, time, os, signal
from webApp import start_web
from final import start_detection
from blipModel import run_blip_once
from locationSimulator import start_simulator
from serialComm import init_serial, send_command, close_serial

import os, signal, time, platform, subprocess, tempfile
from pathlib import Path

last_sent = 0
INTERVAL = 2  # seconds between each serial command
distance = 0

zone_history = []  # store last 5 detections
WINDOW_SIZE = 5
idx = 0
sums = []
trig_flag = False

# --- NEW: navigation time throttle (seconds)
NAV_INTERVAL_SEC = 5
nav_last_ts = 0.0  # will force first iteration to run based on time gate

def pico_say(text: str, lang: str = "en-GB", device: str = "plughw:3,0"):
    """Speak text using pico2wave -> aplay on ALSA device."""
    safe_text = text.replace('"', "'").strip()
    if not safe_text:
        return
    with tempfile.TemporaryDirectory() as td:
        wav = Path(td) / "speech.wav"
        # Generate speech
        gen = subprocess.run(
            ["pico2wave", "-l", lang, "-w", str(wav), safe_text],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        if gen.returncode != 0:
            print(f"[TTS] pico2wave error: {gen.stderr.strip()}")
            return
        # Play audio
        play = subprocess.run(
            ["aplay", "-D", device, str(wav)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        if play.returncode != 0:
            print(f"[TTS] aplay error: {play.stderr.strip()}")


instructions = [
    "No obstacle. Clear go any direction in the line of sight",
    "Clear to go straight or front-left",
    "Clear to go stright or front-right",
    "Move towards front-left",
    "Move towards front-right"
    "Clear to go straight"
    
    ]

instr = ""

IS_MAC = platform.system() == "Darwin"
if not IS_MAC:
    from eventListener import start_listener

def monitor_processes(proc_map, shared):
    for name, proc in proc_map.items():
        shared["status"][name] = "running" if proc.is_alive() else "stopped"

def parse_objects(desc):
    """Extract object names like 'tv', 'bottle' from '2 tvs, 1 bottle'."""
    if desc.strip().lower() == "nothing":
        return []
    parts = [x.strip().split()[-1].rstrip('s') for x in desc.split(',')]
    return parts


def main():
    global nav_last_ts
    ser = init_serial('/dev/ttyACM0')
    with M() as manager:
        shared = manager.dict()
        shared["status"] = manager.dict()
        shared["task_result"] = "No recent task"
        shared["blip_result"] = "No caption yet"
        frame_queue = manager.Queue(maxsize=5)
        shared["serial_response"] = "No response yet"

        if not IS_MAC:
            p_listener = P(target=start_listener, args=(shared,))
        p_web = P(target=start_web, args=(shared, frame_queue))
        p_detect = P(target=start_detection, args=(shared, frame_queue))
        p_sim = P(target=start_simulator, args=(shared,))

        if not IS_MAC:
            p_listener.start()
        p_web.start()
        p_detect.start()
        p_sim.start()

        processes = {"web": p_web, "detector": p_detect, "simulator": p_sim}
        if not IS_MAC:
            processes["listener"] = p_listener

        try:
            while True:
                monitor_processes(processes, shared)
                det_summary = shared.get("detection_summary", None)

                if ser:
                    print("[Main] Sending hardcoded command → ds")
                    distance = send_command("ds", ser)
                    shared["serial_response"] = str(distance) or "-2"
                    
                if det_summary:
                    print(f"[Detection] {det_summary}")
                    zones = [z.strip().lower() for z in det_summary.split("|")]
                    while len(zones) < 3:
                        zones.append("nothing")
                        
                    # --- Maintain rolling history ---
                    zone_history.append(zones)
                    if len(zone_history) > WINDOW_SIZE:
                        zone_history.pop(0)

                    # ---------------- Core control Logic -------------------
                    if "person" in zones[0] or "person" in zones[1] or "person" in zones[2]:
                        trig_flag = True

                    # --- NEW: time-based execution gate (every 5s) in addition to distance condition ---
                    now = time.time()
                    time_gate = (now - nav_last_ts) >= NAV_INTERVAL_SEC

                    if (distance > 0 and distance < 150) or time_gate:
                        if zones[0] == "nothing" and zones[1] == "nothing" and zones[2] == "nothing":
                            if distance < 0:
                                instr = "No obstacle. Clear go any direction in the line of sight"
                            else:
                                instr = "Obstacle " + str(distance) + " centimeters away."
                        elif zones[0] == "nothing" and zones[1] == "nothing" and zones[2] != "nothing":  # right occupied
                            instr = "Clear to go straight or front-left"
                        elif zones[0] == "nothing" and zones[1] != "nothing" and zones[2] == "nothing":  # straight occupied
                            instr = "Clear to go front-left or front right"
                        elif zones[1] == "nothing" and zones[2] == "nothing" and zones[0] != "nothing":  # left occupied
                            instr = "Clear to go stright or front-right"
                        elif zones[1] != "nothing" and zones[2] != "nothing" and zones[0] == "nothing":  # stright right occupied
                            instr = "Move towards front-left"
                        elif zones[0] != "nothing" and zones[1] != "nothing" and zones[2] == "nothing":  # straight left occupied
                            instr = "Move towards front-right"
                        elif zones[0] != "nothing" and zones[2] != "nothing" and zones[1] == "nothing":   # left right occupied
                            instr = "Clear to go straight"
                        elif zones[0] != "nothing" and zones[1] != "nothing" and zones[2] != "nothing":
                            if distance < 0:
                                instr = (zones[0] + " on your left. " +
                                         zones[1] + " on the stright direction" +
                                         zones[2] + " on the right." +
                                         "No obstacle within 2 meters."
                                )
                            else:
                                instr = "Objects in frame. Obstacle " + str(distance) + " centimeters away."
                        
                        print(instr)
                        pico_say(instr)

                        # update time gate after executing this block
                        nav_last_ts = now

                if distance >0 and distance < 100:
                    send_command("m3", ser)

                key = shared.get("key", None)
                if key == "n":  # GPIO trigger event
                    shared["key"] = None
                    print("[Main] GPIO button pressed → running BLIP directly (no subprocess)")
                    try:
                        run_blip_once(shared)
                        pico_say(shared.get('blip_result', 'No output'))
                        print(f"[Main] BLIP result: {shared.get('blip_result', 'No output')}")
                    except Exception as e:
                        print(f"[Main] BLIP execution error: {e}")
                        shared["blip_result"] = "BLIP failed"

                time.sleep(1)
        except KeyboardInterrupt:
            print("\n[Main] Shutting down all processes...")
            for p in processes.values():
                if p.is_alive():
                    os.kill(p.pid, signal.SIGTERM)
            print("[Main] All processes terminated.")
        finally:
            close_serial(ser)

if __name__ == "__main__":
    main()
