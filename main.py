import uvicorn
from fastapi import FastAPI, HTTPException, BackgroundTasks
import asyncio
import json
from pathlib import Path
import numpy as np
import scipy.io.wavfile
import sounddevice as sd
from playwright.async_api import async_playwright
import sys
import re

# Import our handlers
from calendar_handler import find_next_meeting_details
from transcription import transcribe_and_summarize

# --- Configuration ---
COOKIES_FILE = Path("cookies.json")
OUTPUT_AUDIO_FILE = Path("audio/meeting_audio.wav")
FALLBACK_SAMPLE_RATE = 44100
PARTICIPANT_CHECK_INTERVAL = 10 # seconds
POST_MEETING_GRACE_PERIOD = 5 # seconds

app = FastAPI(
    title="Meeting Notes LLM Orchestrator",
    description="An autonomous agent to join meetings, record them, and generate notes.",
    version="0.9.0",
)

def find_monitor_device_index():
    """Tries to find a PulseAudio monitor device to record system audio."""
    devices = sd.query_devices()
    print("Available audio devices:")
    for i, device in enumerate(devices):
        print(f"  {i}: {device['name']}")
    for i, device in enumerate(devices):
        if 'monitor' in device['name'].lower():
            print(f"Found monitor device: {device['name']} (index {i})")
            return i
    print("Warning: No monitor device found. Falling back to default input device.")
    return None

async def run_meeting_bot(meet_link: str, attendees: list[str]):
    """
    Launches a browser, joins the meeting, and records audio until everyone leaves.
    """
    print("--- Starting Meeting Bot (Local) ---")
    if not COOKIES_FILE.exists():
        print(f"Error: {COOKIES_FILE} not found.")
        return

    audio_device_index = find_monitor_device_index()
    try:
        device_info = sd.query_devices(audio_device_index, 'input')
        sample_rate = int(device_info['default_samplerate'])
        print(f"Using device's default sample rate: {sample_rate} Hz")
    except Exception as e:
        print(f"Could not query device sample rate: {e}. Falling back to {FALLBACK_SAMPLE_RATE} Hz.")
        sample_rate = FALLBACK_SAMPLE_RATE

    async with async_playwright() as p:
        print("Launching browser...")
        browser = await p.chromium.launch(headless=True) # Headless False for local testing
        page = None
        try:
            with open(COOKIES_FILE, 'r') as f:
                cookies = json.load(f)
            context = await browser.new_context(storage_state={"cookies": cookies})
            page = await context.new_page()

            print(f"Navigating to {meet_link}...")
            await page.goto(meet_link)

            try:
                await page.locator('button:has-text("Continue without microphone")').click(timeout=10000)
                print("Clicked 'Continue without microphone'.")
            except Exception:
                print("Microphone dialog did not appear.")

            await page.locator('button:has-text("Join now"), button:has-text("Ask to join")').click(timeout=10000)
            print("Successfully joined the meeting.")

            # --- Indefinite Audio Recording ---
            audio_queue = asyncio.Queue()
            def audio_callback(indata, frames, time, status):
                if status:
                    print(status, file=sys.stderr)
                audio_queue.put_nowait(indata.copy())

            with sd.InputStream(samplerate=sample_rate, device=audio_device_index, channels=2, callback=audio_callback):
                print(f"Recording started. Will check for participants every {PARTICIPANT_CHECK_INTERVAL}s.")
                while True:
                    await asyncio.sleep(PARTICIPANT_CHECK_INTERVAL)
                    try:
                        # Click the "Show everyone" button to open the participant list
                        try:
                            await page.get_by_role("button", name=re.compile("Show everyone|Participants")).click(timeout=5000)
                        except Exception:
                            # The participant list might already be open, or the button is not immediately available.
                            pass

                        participant_count = await page.locator('[data-participant-id]').count()
                        print(f"Participant count: {participant_count}")
                        if participant_count <= 1:
                            print("Bot is the only one left. Waiting for grace period...")
                            await asyncio.sleep(POST_MEETING_GRACE_PERIOD)
                            # Final check
                            participant_count = await page.locator('[data-participant-id]').count()
                            if participant_count <= 1:
                                print("Grace period over. Ending recording.")
                                break # Exit loop to stop recording
                    except Exception as e:
                        print(f"Could not determine participant count. Assuming meeting is ongoing. Error: {e}")
            
            print("Recording finished. Processing audio...")
            audio_data = []
            while not audio_queue.empty():
                audio_data.append(audio_queue.get_nowait())
            
            if not audio_data:
                print("No audio was recorded.")
            else:
                recording = np.concatenate(audio_data, axis=0)
                scipy.io.wavfile.write(OUTPUT_AUDIO_FILE, sample_rate, recording)
                print(f"Audio saved to {OUTPUT_AUDIO_FILE}")
                # Start transcription and summarization in the background
                asyncio.create_task(transcribe_and_summarize(OUTPUT_AUDIO_FILE, attendees))


            print("Leaving the call...")
            await page.locator('button[aria-label="Leave call"]').click()
            await asyncio.sleep(2) # Brief pause after leaving

        except Exception as e:
            print(f"An error occurred: {e}")
            if page:
                await page.screenshot(path="debug_screenshot.png")
                print("Saved a debug screenshot to debug_screenshot.png")
        finally:
            print("Closing browser.")
            await browser.close()
            print("--- Meeting Bot Finished ---")

@app.post("/join-next-meeting")
async def join_next_meeting(background_tasks: BackgroundTasks):
    print("Received request to join next meeting...")
    meet_link, attendees = find_next_meeting_details()
    if not meet_link:
        raise HTTPException(status_code=404, detail="No upcoming Google Meet link found.")
    print(f"Found meeting link: {meet_link}")
    print(f"Attendees: {attendees}")
    background_tasks.add_task(run_meeting_bot, meet_link, attendees)
    return {"status": "processing", "meet_link": meet_link, "message": "Bot is joining and will record until the meeting ends."}

if __name__ == "__main__":
    print("Starting Meeting Notes LLM Orchestrator server...")
    uvicorn.run(app, host="0.0.0.0", port=8000)

