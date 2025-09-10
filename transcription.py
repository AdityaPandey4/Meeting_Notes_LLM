import os
import google.generativeai as genai
from pathlib import Path
from dotenv import load_dotenv
from calendar_handler import send_email
import asyncio

load_dotenv()

async def transcribe_and_summarize(audio_file_path: Path, attendees: list[str]):
    """
    Uploads the audio file, transcribes it, generates meeting notes, and emails them to attendees.
    """
    print("--- Starting Transcription and Summarization ---")
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        print("Error: GOOGLE_API_KEY environment variable not set.")
        return

    try:
        genai.configure(api_key=api_key)

        print(f"Uploading file: {audio_file_path}...")
        audio_file = genai.upload_file(path=audio_file_path)
        print(f"Completed upload: {audio_file.uri}")

        model = genai.GenerativeModel(model_name="models/gemini-2.5-pro")

        # Prompt for transcription
        print("Starting Transcription")
        prompt = "Please transcribe this audio. If any part of the audio is in hindi translate it to english and transcribe the entire duration of the audio"

        response = await model.generate_content_async([prompt, audio_file])
        transcription = response.text

        print("--- Transcription Complete ---")
        print(transcription)
        print("-------------------------------------")

        # Summarization
        print("Waiting for 60 seconds to avoid hitting API rate limits...")
        await asyncio.sleep(60)
        
        print("Summarizing transcription into meeting notes...")
        notes_prompt = f"Based on the following transcription, please generate concise meeting notes. Include a title, a summary of the discussion, key decisions made, and any action items. Provide points for each topic.\n\nTranscription:\n{transcription}"
        notes_response = await model.generate_content_async(notes_prompt)
        meeting_notes = notes_response.text

        print("--- Meeting Notes Complete ---")
        print(meeting_notes)
        print("------------------------------")

        # Save notes to a file
        notes_file_path = audio_file_path.with_suffix(".txt")
        with open(notes_file_path, "w") as f:
            f.write("Transcription:\n\n" + transcription)
            f.write("\n\n---\n\nMeeting Notes:\n\n" + meeting_notes)
        print(f"Meeting notes saved to {notes_file_path}")

        # Email notes to attendees
        if attendees:
            print("Emailing notes to attendees...")
            subject = "Meeting Notes"
            for attendee in attendees:
                send_email(attendee, subject, meeting_notes)
            print("Emails sent.")

    except Exception as e:
        print(f"An error occurred during the Gemini API call: {e}")
    finally:
        # Clean up the uploaded file
        if 'audio_file' in locals() and audio_file:
            print(f"Deleting uploaded file: {audio_file.name}")
            genai.delete_file(audio_file.name)
        print("--- Transcription and Summarization Finished ---")
