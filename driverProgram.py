from multiprocessing import Process as P, Manager as M
import platform, time, os, signal
from webApp import start_web
from final import start_detection
from blipModel import run_blip_once
from locationSimulator import start_simulator
from serialComm import init_serial, send_command, close_serial

last_sent = 0
INTERVAL = 2  # seconds between each serial command
distance = 0

instr = ""

IS_MAC = platform.system() == "Darwin"
if not IS_MAC:
    from eventListener import start_listener

def monitor_processes(proc_map, shared):
    for name, proc in proc_map.items():
        shared["status"][name] = "running" if proc.is_alive() else "stopped"



def main():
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
                    print(zones[0])
                    print(zones[1])
                    print(zones[2])
                    
                    if zones[0] == "nothing" and zones[1] == "nothing" and zones[2] == "nothing":
                        instr = "No obstacle. Clear go any direction in the line of sight"
                    elif zones[0] == "nothing" and zones[1] == "nothing":
                        instr = "Clear to go straight or front-left"
                    elif zones[1] == "nothing" and zones[2] == "nothing":
                        instr = "Clear to go stright or front-right"
                    elif zones[1] != "nothing" and zones[2] != "nothing":
                        instr = "Move towards front-left"
                    elif zones[0] == "nothing" and zones[1] == "nothing":
                        instr = "Move towards front-right"
                    elif zones[0] == "nothing" and zones[1] == "nothing":
                        instr = "Clear to go straight"
                    
                    
                    print(instr)

                if distance >0 and distance < 100:
                    send_command("m3", ser)

                key = shared.get("key", None)
                if key == "n":  # GPIO trigger event
                    shared["key"] = None
                    print("[Main] GPIO button pressed → launching BLIP process")
                    p_blip = P(target=run_blip_once, args=(shared,))
                    p_blip.start()
                    p_blip.join(timeout=30)
                    if p_blip.is_alive():
                        os.kill(p_blip.pid, signal.SIGTERM)
                    print(f"[Main] BLIP result: {shared.get('blip_result', 'No output')}")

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

