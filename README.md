# Meeting Notes LLM Orchestrator

An autonomous API-driven agent that joins Google Meet calls, records the conversation, and generates and distributes summarized meeting notes.

## Overview

This project provides an API to automate the entire process of documenting Google Meet meetings. When triggered, the orchestrator finds the next upcoming meeting in a Google Calendar, joins it using a browser automation agent, records the audio until all participants have left, and then uses the Gemini API to transcribe and summarize the discussion. The final notes are then emailed to all meeting attendees.

The system is designed to be deployed as a backend service, with the current focus on resolving system-level audio configuration for a cloud deployment.

## Features

- **Automatic Meeting Discovery:** Scans Google Calendar for the next scheduled event with a Google Meet link.
- **Autonomous Meeting Participant:** Joins the meeting and intelligently handles pre-join UI elements.
- **Dynamic Audio Recording:** Records meeting audio and only stops after the last participant leaves, with a configurable grace period.
- **Transcription & Summarization:** Uses the Gemini API to transcribe the full audio and generate concise, structured meeting notes including summaries, decisions, and action items.
- **Automatic Distribution:** Emails the generated notes to all meeting attendees.
- **API-Driven:** The entire process is initiated via a simple POST request.

## Tech Stack

- **Backend:** Python, FastAPI, Uvicorn
- **Google Integration:** `google-api-python-client` for Calendar and Gmail APIs.
- **Browser Automation:** Playwright
- **Audio Handling:** `sounddevice`, `numpy`, `scipy`
- **AI & Language Models:** Google Gemini API (`google-generativeai`)
- **Configuration:** `python-dotenv`

## Architecture & Deployment

The application runs as a FastAPI server. The primary endpoint `/join-next-meeting` triggers a background task that executes the entire workflow.

### Planned AWS Deployment

The goal is to deploy this system on AWS for a scalable and serverless architecture. The proposed services include:
- **AWS EC2:** To host the main application and the browser automation agent.
- **AWS Lambda:** For handling specific, event-driven tasks like post-processing or notifications.
- **Amazon S3:** For storing audio recordings and generated notes.

### Current Bottleneck

The primary blocker for the EC2 deployment is **system audio configuration**. The current implementation relies on `sounddevice` which requires a properly configured audio server (like PulseAudio) with a monitor/loopback device to capture system audio output. A standard headless EC2 instance does not have a virtual audio device by default, resulting in silent or empty recordings. Resolving this requires system-level administration on the EC2 instance to create a virtual audio sink and source.

## Getting Started (Local Setup)

### Prerequisites

- Python 3.9+
- A Google Cloud Platform project with the **Google Calendar API** and **Gmail API** enabled.
- `credentials.json` file for Google OAuth2.
- A `cookies.json` file for authenticating with Google Meet.

### Installation

1.  **Clone the repository:**
    ```bash
    git clone <your-repository-url>
    cd Meeting_notes_LLM
    ```

2.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt 
    ```
    *(Note: A `requirements.txt` file should be created for a production setup)*

### Configuration

1.  **Google API Credentials:**
    - Follow the [Google API documentation](https://developers.google.com/workspace/guides/create-credentials) to create OAuth 2.0 Client ID credentials.
    - Download the credentials file and save it as `credentials.json` in the root directory.
    - The first time you run the application, you will be prompted to authorize access to your Google account. This will create a `token.json` file.

2.  **Google Meet Authentication:**
    - You need to provide a `cookies.json` file to allow the Playwright browser to be logged into a Google account.
    - You can use a tool like the [Get cookies.txt](https://chrome.google.com/webstore/detail/get-cookiestxt-locally/bmojbnzaafdmoagmmdgegefnchmchoae) Chrome extension to export your cookies for `meet.google.com`.

3.  **Environment Variables:**
    - Create a `.env` file in the root directory.
    - Add your Google API Key for the Gemini model:
      ```
      GOOGLE_API_KEY="your_gemini_api_key"
      ```

## API Usage

### Start the Server

```bash
uvicorn main:app --host 0.0.0.0 --port 8000
```

### Trigger the Meeting Bot

Send a POST request to the `/join-next-meeting` endpoint.

```bash
curl -X POST http://localhost:8000/join-next-meeting
```

**Response:**
```json
{
  "status": "processing",
  "meet_link": "https://meet.google.com/xxx-xxxx-xxx",
  "message": "Bot is joining and will record until the meeting ends."
}
```

The server will then start the process in the background. Check the server logs for real-time updates.
