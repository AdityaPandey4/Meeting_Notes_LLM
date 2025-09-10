Of course. This is a crucial step for maintaining context. Here is a complete and detailed prompt you can provide to the Gemini CLI. It encapsulates our entire journey, the architecture, the tech stack, and our current position.

---

### **Prompt for Gemini CLI**

**Project Context: The Meeting Notes LLM Orchestrator**

You are an expert AI software architect and Python developer. I am providing you with the full context for a project we are building. Your task is to understand this context and then help me implement the next logical step.

**1. Project Overview & Objective:**

The primary goal is to create an autonomous system, named the "Meeting Notes LLM Orchestrator," that automatically joins Google Meet calls, records the meeting audio, and uses a Large Language Model to generate and distribute a summary of the meeting. A key requirement is handling multilingual conversations (e.g., a mix of Hindi and English).

**2. The Architecture: The "Smart Orchestrator" Model**

After considering several approaches, we have designed a cost-effective, on-demand architecture that combines serverless and virtual server components.

*   **The "Alarm Clock" (Serverless):** An **Amazon EventBridge** schedule triggers an **AWS Lambda** function every 15 minutes. The *intended* logic for this Lambda is to check a Google Calendar for upcoming meetings.
*   **The "Wake-Up Call" (Serverless to VM):** When the Lambda function detects an upcoming meeting, its primary job is to send a command to **start a specific AWS EC2 instance**. This ensures the powerful virtual machine is only running (and incurring costs) when it's needed.
*   **The "Worker" (Virtual Machine):** The **AWS EC2** instance (`t2.micro`, free tier) is the main workhorse. When it boots up, it is configured to automatically run our core application.
*   **The "Brain" (Backend Application):** The core application running on the EC2 instance is a **FastAPI** web server. It listens for API calls that trigger the bot's actions.
*   **The "Participant" (Headless Browser):** When triggered, the FastAPI application uses **Playwright** to launch a headless Chromium browser. This browser acts as a "robot participant" that navigates to the Google Meet link.
*   **The "Ears" (Virtual Audio Plumbing):** The EC2 instance is configured with a **PulseAudio** virtual audio sink. The headless browser's audio output is routed to this virtual sink, which acts as a virtual microphone. A Python script using the `sounddevice` library listens to this virtual microphone to record the meeting audio.

**3. The Tech Stack:**

*   **Cloud Infrastructure:** AWS (EC2, Lambda, EventBridge, IAM for permissions).
*   **Operating System:** Ubuntu 22.04 LTS on EC2.
*   **Backend Framework:** Python with FastAPI and Uvicorn.
*   **Browser Automation:** Playwright with headless Chromium.
*   **Authentication:**
    *   **Google Meet:** Pre-exported `cookies.json` file to bypass interactive login.
    *   **Google Calendar (Future):** OAuth 2.0 credentials (`credentials.json` and `token.json`).
*   **Audio System:**
    *   **System-level:** PulseAudio (for creating permanent virtual audio devices: a null sink and a remap source).
    *   **Python Libraries:** `sounddevice`, `numpy`, and `scipy` for capturing and saving audio.

**4. Current Stage of Implementation (As of right now):**

**We have successfully built and debugged the entire pipeline up to the point of audio capture.**

Specifically, the system can:
*   Be triggered by a `curl` command to a `/join-and-record` endpoint on the FastAPI server running on the EC2 instance.
*   Successfully launch a headless Playwright browser.
*   Use a `cookies.json` file to authenticate and bypass the Google login screen.
*   Intelligently handle the "Do you want people to see and hear you?" permissions pop-up that appears on the first use.
*   Reliably find and click the "Join now" or "Ask to join" button to enter the Google Meet call.
*   Once in the call, it successfully records the audio from the PulseAudio virtual device for a predetermined duration (e.g., 60 seconds).
*   Save this captured audio as a `meeting_audio.wav` file on the EC2 instance's filesystem.

**Our last successful action was generating a valid `meeting_audio.wav` file from a live Google Meet call.**

---

After providing this context, you can then ask your specific question. For example:

**"Now, with this full context, our next step is to implement the LLM part. I have a suggestion for this. We need to take the `meeting_audio.wav` file, send it to the Gemini API for transcription and summarization, and print the results. Please provide the next steps and the Python code to integrate this functionality into our existing `main.py` file."**