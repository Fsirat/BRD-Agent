"""
Gmail Bot for Modal.com
Fetches recent email subjects on a scheduled basis.
"""

import modal
import pickle
import base64
from datetime import datetime

# Create Modal app
app = modal.App("gmail-bot")

# Define the container image with Google API dependencies
image = (
    modal.Image.debian_slim()
    .pip_install(
        "google-auth>=2.0.0",
        "google-auth-oauthlib>=1.0.0",
        "google-auth-httplib2>=0.1.0",
        "google-api-python-client>=2.0.0",
    )
)

# Create a secret reference (you'll create this in Modal dashboard)
gmail_secret = modal.Secret.from_name("gmail-credentials")


@app.function(
    image=image,
    secrets=[gmail_secret],
    schedule=modal.Cron("*/15 * * * *"),  # Run every 15 minutes
    timeout=300,  # 5 minutes max
)
def fetch_recent_emails():
    """
    Fetch and display recent email subjects from Gmail.
    Runs on a schedule defined above.
    """
    import os
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    
    print(f"\n{'='*60}")
    print(f"Gmail Bot Run - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*60}\n")
    
    try:
        # Load credentials from Modal secret
        # The secret should contain the token.pickle file content as base64
        token_data = base64.b64decode(os.environ["TOKEN_PICKLE_B64"])
        creds = pickle.loads(token_data)
        
        # Build Gmail service
        service = build('gmail', 'v1', credentials=creds)
        
        # Fetch recent messages (last 10)
        print("Fetching recent emails...")
        results = service.users().messages().list(
            userId='me',
            maxResults=10,
            labelIds=['INBOX']
        ).execute()
        
        messages = results.get('messages', [])
        
        if not messages:
            print("No messages found.")
            return {"status": "success", "count": 0, "emails": []}
        
        print(f"\nFound {len(messages)} recent emails:\n")
        
        email_list = []
        for i, message in enumerate(messages, 1):
            # Get message details
            msg = service.users().messages().get(
                userId='me',
                id=message['id'],
                format='metadata',
                metadataHeaders=['From', 'Subject', 'Date']
            ).execute()
            
            # Extract headers
            headers = msg['payload']['headers']
            subject = next((h['value'] for h in headers if h['name'] == 'Subject'), 'No Subject')
            sender = next((h['value'] for h in headers if h['name'] == 'From'), 'Unknown')
            date = next((h['value'] for h in headers if h['name'] == 'Date'), 'Unknown')
            
            print(f"{i}. {subject}")
            print(f"   From: {sender}")
            print(f"   Date: {date}")
            print()
            
            email_list.append({
                "subject": subject,
                "from": sender,
                "date": date,
                "id": message['id']
            })
        
        print(f"{'='*60}")
        print(f"Successfully processed {len(email_list)} emails")
        print(f"{'='*60}\n")
        
        return {
            "status": "success",
            "count": len(email_list),
            "emails": email_list,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        print(f"\nError: {str(e)}")
        import traceback
        traceback.print_exc()
        return {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }


@app.function(image=image, secrets=[gmail_secret])
def test_connection():
    """
    Test function to verify Gmail connection works.
    Run this manually before deploying the scheduled version.
    """
    print("Testing Gmail connection...")
    result = fetch_recent_emails.local()
    return result


# For local testing
@app.local_entrypoint()
def main():
    """
    Local entry point for testing.
    Run with: modal run execution/gmail_bot.py
    """
    print("Running Gmail bot locally...")
    result = test_connection.remote()
    print(f"\nResult: {result}")
