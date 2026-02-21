"""
Google OAuth Authentication Setup
Handles authentication for Gmail and Google Drive APIs.
"""

import os
import pickle
from pathlib import Path
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

# Define the scopes for Gmail and Google Drive
SCOPES = [
    'https://www.googleapis.com/auth/gmail.readonly',
    'https://www.googleapis.com/auth/gmail.send',
    'https://www.googleapis.com/auth/gmail.modify',
    'https://www.googleapis.com/auth/drive.file',
    'https://www.googleapis.com/auth/drive',
    'https://www.googleapis.com/auth/spreadsheets',
]

CREDENTIALS_FILE = 'credentials.json'
TOKEN_FILE = 'token.pickle'


def authenticate():
    """
    Authenticate with Google APIs using OAuth 2.0.
    
    Returns:
        Credentials object for authenticated API access
    """
    creds = None
    
    # Check if token file exists
    if os.path.exists(TOKEN_FILE):
        with open(TOKEN_FILE, 'rb') as token:
            creds = pickle.load(token)
    
    # If credentials are invalid or don't exist, authenticate
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            print("Refreshing expired credentials...")
            creds.refresh(Request())
        else:
            if not os.path.exists(CREDENTIALS_FILE):
                raise FileNotFoundError(
                    f"Credentials file '{CREDENTIALS_FILE}' not found. "
                    "Please download it from Google Cloud Console."
                )
            
            print("Starting OAuth flow...")
            print("A browser window will open for authentication.")
            flow = InstalledAppFlow.from_client_secrets_file(
                CREDENTIALS_FILE, SCOPES
            )
            creds = flow.run_local_server(port=0)
        
        # Save credentials for future use
        with open(TOKEN_FILE, 'wb') as token:
            pickle.dump(creds, token)
        print(f"Credentials saved to {TOKEN_FILE}")
    
    return creds


def get_gmail_service():
    """
    Get authenticated Gmail API service.
    
    Returns:
        Gmail API service object
    """
    creds = authenticate()
    return build('gmail', 'v1', credentials=creds)


def get_drive_service():
    """
    Get authenticated Google Drive API service.
    
    Returns:
        Drive API service object
    """
    creds = authenticate()
    return build('drive', 'v3', credentials=creds)


def get_sheets_service():
    """
    Get authenticated Google Sheets API service.
    
    Returns:
        Sheets API service object
    """
    creds = authenticate()
    return build('sheets', 'v4', credentials=creds)


def test_connection():
    """
    Test the connection to Gmail and Google Drive.
    """
    print("\n" + "="*60)
    print("Testing Google API Connections")
    print("="*60 + "\n")
    
    try:
        # Test Gmail
        print("Testing Gmail API...")
        gmail = get_gmail_service()
        profile = gmail.users().getProfile(userId='me').execute()
        print(f"✓ Gmail connected successfully!")
        print(f"  Email: {profile['emailAddress']}")
        print(f"  Total messages: {profile['messagesTotal']}")
        
        # Test Drive
        print("\nTesting Google Drive API...")
        drive = get_drive_service()
        about = drive.about().get(fields="user,storageQuota").execute()
        print(f"✓ Google Drive connected successfully!")
        print(f"  User: {about['user']['displayName']}")
        print(f"  Email: {about['user']['emailAddress']}")
        
        # Test Sheets
        print("\nTesting Google Sheets API...")
        sheets = get_sheets_service()
        print(f"✓ Google Sheets connected successfully!")
        
        print("\n" + "="*60)
        print("All connections successful! ✓")
        print("="*60 + "\n")
        
        return True
        
    except Exception as e:
        print(f"\n✗ Error: {str(e)}")
        return False


if __name__ == "__main__":
    test_connection()
