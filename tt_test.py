#!/usr/bin/env python3
"""
Simple Text-to-Speech (TTS) test script for Jetson Docker containers.
Uses system-level espeak-ng + aplay to ensure audio output works.
"""

import subprocess

def speak(text: str):
    """Speak text via espeak-ng and ALSA output."""
    try:
        # Use espeak-ng to generate audio and pipe to ALSA aplay
        subprocess.run(f'espeak-ng "{text}" | aplay', shell=True, check=True)
    except subprocess.CalledProcessError as e:
        print(f"[TTS Error] Command failed: {e}")
    except Exception as e:
        print(f"[TTS Error] {e}")

if __name__ == "__main__":
    print("[TTS Test] Speaking inside Docker...")
    speak("Hello! This is a test of text to speech inside the Jetson Docker container.")
    print("[TTS Test] Done.")
