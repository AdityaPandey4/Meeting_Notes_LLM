import datetime
import os.path
import re
import base64
from email.mime.text import MIMEText

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

# If modifying these scopes, delete the file token.json.
SCOPES = ["https://www.googleapis.com/auth/calendar.readonly", "https://www.googleapis.com/auth/gmail.send"]
CREDENTIALS_FILE = "credentials.json"
TOKEN_FILE = "token.json"

def get_google_api_service(service_name, version):
    """Creates a Google API service object."""
    creds = None
    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists(CREDENTIALS_FILE):
                print("Error: credentials.json not found. Please follow the instructions to create it.")
                return None
            flow = InstalledAppFlow.from_client_secrets_file(
                CREDENTIALS_FILE, SCOPES
            )
            creds = flow.run_local_server(port=0)
        with open(TOKEN_FILE, "w") as token:
            token.write(creds.to_json())

    try:
        service = build(service_name, version, credentials=creds)
        return service
    except HttpError as error:
        print(f"An error occurred: {error}")
        return None

def find_next_meeting_details():
    """
    Finds the Google Meet link and attendees for the next upcoming event.
    """
    service = get_google_api_service("calendar", "v3")
    if not service:
        return None, None

    now = datetime.datetime.utcnow().isoformat() + "Z"  # 'Z' indicates UTC time

    events_result = (
        service.events()
        .list(
            calendarId="primary",
            timeMin=now,
            maxResults=10,
            singleEvents=True,
            orderBy="startTime",
        )
        .execute()
    )
    events = events_result.get("items", [])

    if not events:
        print("No upcoming events found.")
        return None, None

    for event in events:
        meet_link = event.get("hangoutLink")
        attendees = [attendee['email'] for attendee in event.get("attendees", [])]

        if meet_link:
            print(f"Found meeting link for event: {event['summary']}")
            return meet_link, attendees

        location = event.get("location", "")
        description = event.get("description", "")
        meet_pattern = r"https://meet\.google\.com/[a-zA-Z0-9\-]+?"
        
        if location and (match := re.search(meet_pattern, location)):
            print(f"Found meeting link in 'location' for event: {event['summary']}")
            return match.group(0), attendees
            
        if description and (match := re.search(meet_pattern, description)):
            print(f"Found meeting link in 'description' for event: {event['summary']}")
            return match.group(0), attendees

    print("No Google Meet link found in the next 10 upcoming events.")
    return None, None

def send_email(to, subject, body):
    """Sends an email using the Gmail API."""
    service = get_google_api_service("gmail", "v1")
    if not service:
        return

    try:
        message = MIMEText(body)
        message["to"] = to
        message["subject"] = subject
        create_message = {'raw': base64.urlsafe_b64encode(message.as_bytes()).decode()}
        
        send_message = (
            service.users()
            .messages()
            .send(userId="me", body=create_message)
            .execute()
        )
        print(f"Message Id: {send_message['id']}")
    except HttpError as error:
        print(f"An error occurred: {error}")

if __name__ == "__main__":
    link, attendees = find_next_meeting_details()
    if link:
        print(f"Next meeting link: {link}")
        print(f"Attendees: {attendees}")

