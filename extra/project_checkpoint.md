# Project Checkpoint: Meeting Notes LLM Orchestrator

**Date:** 2025-09-08

This document summarizes the current state of the project, its architecture, and the progress made so far.

## 1. Project Overview & Objective

The primary goal is to create an autonomous system that can:
1.  Automatically find an upcoming Google Meet call from a Google Calendar.
2.  Join the meeting as a participant.
3.  Record the entire meeting's audio.
4.  Stop recording and leave the call after all other participants have left.
5.  (Future) Process the recorded audio to generate and distribute meeting notes.

## 2. Current Architecture (Local Version)

We have successfully built and tested a local version of the application with the following architecture:

*   **Core Application:** A Python FastAPI server running on the local machine.
*   **Trigger:** A user makes a POST request to the `/join-next-meeting` endpoint.
*   **Calendar Integration:** The server uses the Google Calendar API (via `calendar_handler.py`) with OAuth2 to find the next scheduled Google Meet link.
*   **Browser Automation:** The application uses Playwright to launch a local (non-headless) Chromium browser, authenticates using a `cookies.json` file, and navigates to the meeting.
*   **Meeting Join Logic:** The bot intelligently handles pre-join dialogs (like the microphone permission prompt) and clicks the "Join now" button.
*   **Dynamic Recording:** The bot uses the `sounddevice` library to record audio. It dynamically detects the system's default sample rate to avoid errors.
*   **Intelligent Meeting Loop:** Once in the call, the bot periodically checks the participant count. It continues to record as long as other participants are present.
*   **Automatic Shutdown:** Once the bot is the only participant left in the call, it waits for a 5-second grace period, stops the recording, saves the complete audio to `meeting_audio.wav`, and clicks the "Leave call" button.

### Tech Stack

*   **Backend:** Python, FastAPI, Uvicorn
*   **Google Integration:** `google-api-python-client` for Calendar API.
*   **Browser Automation:** Playwright
*   **Audio:** `sounddevice`, `numpy`, `scipy`

## 3. Current Status & Accomplishments

The local version of the project is feature-complete up to the final LLM step. The entire pipeline is working:

- The server starts correctly.
- The bot can successfully find a meeting link from Google Calendar.
- The bot reliably joins the meeting.
- The bot records audio for the entire duration of the meeting.
- The bot correctly identifies when the meeting is over, saves the audio, and leaves the call.

## 4. Known Issues & Next Steps

1.  **Local Audio Source:** The current local setup records from the default input device (likely the microphone), not the system's audio output. To record the actual meeting audio, a **virtual audio loopback device** needs to be configured on the local machine. This is a system administration task.

2.  **EC2 Silent Audio:** The original issue of silent recordings on the headless EC2 instance remains. This is confirmed to be an issue with the PulseAudio server configuration on the EC2 instance itself, not with the Python script.

3.  **LLM Integration:** The final and most important step has not been implemented. The next phase of the project will be to take the `meeting_audio.wav` file and integrate it with a speech-to-text and summarization service (like the Gemini API).
