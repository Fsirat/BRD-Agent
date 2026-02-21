"""
AI Email Bot - Simplified Single-File Version for Modal

This version bundles all functionality into one file for easier Modal deployment.
"""

import os
import sys
import pickle
import base64
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from email.mime.text import MIMEText

import modal

# Modal app setup
app = modal.App("ai-email-bot")

# Create Modal image with all dependencies
image = modal.Image.debian_slim(python_version="3.11").pip_install(
    "google-api-python-client>=2.0.0",
    "google-auth-httplib2>=0.1.0",
    "google-auth-oauthlib>=1.0.0",
    "google-auth>=2.0.0",
    "openai>=1.0.0"
)

# Modal secrets
gmail_secret = modal.Secret.from_name("gmail-credentials")
openai_secret = modal.Secret.from_name("openai-api-key")


@app.function(
    image=image,
    secrets=[gmail_secret, openai_secret],
    schedule=modal.Cron("*/1 * * * *"),  # Every 60 seconds
    timeout=300,
)
def process_emails():
    """Main email processing function - runs every 60 seconds."""
    
    # Import inside function (available in Modal container)
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError
    from openai import OpenAI
    
    print(f"\n{'='*70}")
    print(f"AI Email Bot - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*70}\n")
    
    try:
        # Load Gmail credentials
        token_data = base64.b64decode(os.environ["TOKEN_PICKLE_B64"])
        creds = pickle.loads(token_data)
        
        # Initialize services
        gmail = build('gmail', 'v1', credentials=creds)
        drive = build('drive', 'v3', credentials=creds)
        
        # Initialize OpenAI
        openai_key = os.environ.get("OPENAI_API_KEY")
        if not openai_key:
            return {"status": "error", "error": "Missing OpenAI API key"}
        
        ai_client = OpenAI(api_key=openai_key)
        
        # Get or create "AI Processed" label
        print("=== Setting up labels ===")
        ai_label_id = get_or_create_label(gmail, "AI Processed")
        
        # Configuration (you can update these)
        IGNORE_SENDERS = [
            "your-email@gmail.com",  # Update with your email
        ]
        ACCOUNTING_EMAIL = "accounting@example.com"  # Update with accounting email
        
        # Fetch unprocessed emails
        print("\n=== Fetching emails ===")
        messages = fetch_unprocessed_emails(gmail, ai_label_id, IGNORE_SENDERS)
        
        if not messages:
            print("No new emails to process")
            return {"status": "success", "processed": 0}
        
        print(f"Found {len(messages)} unprocessed emails\n")
        
        # Process each email
        processed = 0
        failed = 0
        
        for i, msg in enumerate(messages, 1):
            try:
                print(f"\n{'='*70}")
                print(f"Email {i}/{len(messages)}")
                print(f"{'='*70}")
                
                # Get email details
                metadata = get_email_metadata(gmail, msg['id'])
                print(f"From: {metadata['from']}")
                print(f"Subject: {metadata['subject']}")
                
                # Classify with AI
                category = classify_email(
                    ai_client,
                    metadata['subject'],
                    metadata['from'],
                    metadata['body']
                )
                print(f"Category: {category}")
                
                # Take action based on category
                if category in ['Social', 'Promotional']:
                    # Archive
                    gmail.users().messages().modify(
                        userId='me',
                        id=msg['id'],
                        body={'removeLabelIds': ['UNREAD', 'INBOX']}
                    ).execute()
                    print("  -> Archived")
                
                elif category == 'Accounting':
                    # Forward
                    forward_email(gmail, msg['id'], ACCOUNTING_EMAIL, metadata)
                    print(f"  -> Forwarded to {ACCOUNTING_EMAIL}")
                
                elif category in ['Personal', 'Primary']:
                    # Generate draft reply
                    draft = generate_draft_reply(
                        ai_client,
                        metadata['subject'],
                        metadata['from'],
                        metadata['body']
                    )
                    if draft:
                        create_draft(gmail, msg['id'], msg['threadId'], metadata, draft)
                        print("  -> Created draft reply")
                
                else:
                    # Just label it
                    print(f"  -> Labeled as {category}")
                
                # Save attachments to Drive (if any)
                save_attachments_to_drive(gmail, drive, msg['id'], category, metadata['from'])
                
                # Mark as processed
                gmail.users().messages().modify(
                    userId='me',
                    id=msg['id'],
                    body={'addLabelIds': [ai_label_id]}
                ).execute()
                print("  -> Marked as AI Processed")
                
                processed += 1
                
            except Exception as e:
                print(f"Error processing email: {e}")
                failed += 1
        
        print(f"\n{'='*70}")
        print(f"Summary: {processed} processed, {failed} failed")
        print(f"{'='*70}\n")
        
        return {
            "status": "success",
            "processed": processed,
            "failed": failed,
            "total": len(messages)
        }
        
    except Exception as e:
        print(f"Fatal error: {e}")
        import traceback
        traceback.print_exc()
        return {"status": "error", "error": str(e)}


def get_or_create_label(gmail, label_name: str) -> str:
    """Get or create a Gmail label."""
    try:
        # Check if exists
        results = gmail.users().labels().list(userId='me').execute()
        labels = results.get('labels', [])
        
        for label in labels:
            if label['name'].lower() == label_name.lower():
                return label['id']
        
        # Create new label
        label_obj = {
            'name': label_name,
            'labelListVisibility': 'labelShow',
            'messageListVisibility': 'show'
        }
        created = gmail.users().labels().create(userId='me', body=label_obj).execute()
        print(f"Created label: {label_name}")
        return created['id']
    except Exception as e:
        print(f"Error with label: {e}")
        return None


def fetch_unprocessed_emails(gmail, ai_label_id: str, ignore_senders: List[str]) -> List[Dict]:
    """Fetch emails that haven't been processed."""
    try:
        # Build query
        time_ago = datetime.now() - timedelta(minutes=20)
        timestamp = int(time_ago.timestamp())
        
        query_parts = [
            "in:inbox",
            f"-label:{ai_label_id}",
            f"after:{timestamp}"
        ]
        
        for sender in ignore_senders:
            query_parts.append(f"-from:{sender}")
        
        query = " ".join(query_parts)
        
        results = gmail.users().messages().list(userId='me', q=query).execute()
        messages = results.get('messages', [])
        
        return messages
    except Exception as e:
        print(f"Error fetching emails: {e}")
        return []


def get_email_metadata(gmail, message_id: str) -> Dict:
    """Extract metadata from email."""
    try:
        msg = gmail.users().messages().get(userId='me', id=message_id, format='full').execute()
        
        headers = msg['payload']['headers']
        metadata = {
            'subject': '',
            'from': '',
            'to': '',
            'body': msg.get('snippet', '')
        }
        
        for header in headers:
            name = header['name'].lower()
            if name == 'subject':
                metadata['subject'] = header['value']
            elif name == 'from':
                metadata['from'] = header['value']
            elif name == 'to':
                metadata['to'] = header['value']
        
        return metadata
    except Exception as e:
        print(f"Error getting metadata: {e}")
        return {}


def classify_email(ai_client, subject: str, sender: str, body: str) -> str:
    """Classify email using AI."""
    categories = {
        'Personal': 'Personal emails from friends and family',
        'Social': 'Social media notifications',
        'Promotional': 'Marketing emails and promotions',
        'Accounting': 'Invoices, receipts, financial documents',
        'Sales': 'Sales inquiries and business opportunities',
        'Recruitment': 'Job offers and recruitment',
        'Primary': 'Important work emails',
        'Misc': 'Everything else'
    }
    
    category_list = "\n".join([f"- {k}: {v}" for k, v in categories.items()])
    
    prompt = f"""Classify this email into ONE category. Respond with ONLY the category name.

Categories:
{category_list}

Email:
From: {sender}
Subject: {subject}
Body: {body[:500]}

Category:"""
    
    for attempt in range(3):
        try:
            response = ai_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are an email classifier. Respond with only the category name."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=50
            )
            
            result = response.choices[0].message.content.strip()
            
            # Match category
            for cat in categories.keys():
                if cat.lower() in result.lower():
                    return cat
            
            return 'Misc'
        except Exception as e:
            print(f"Classification attempt {attempt + 1} failed: {e}")
            if attempt < 2:
                time.sleep(2 ** attempt)
    
    return 'Misc'


def generate_draft_reply(ai_client, subject: str, sender: str, body: str) -> Optional[str]:
    """Generate a draft reply using AI."""
    prompt = f"""Write a friendly, professional reply to this email.

Original Email:
From: {sender}
Subject: {subject}
Body: {body[:1000]}

Your reply:"""
    
    try:
        response = ai_client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are a helpful email assistant."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=300
        )
        
        return response.choices[0].message.content.strip()
    except Exception as e:
        print(f"Draft generation failed: {e}")
        return None


def forward_email(gmail, message_id: str, to_email: str, metadata: Dict):
    """Forward email to another address."""
    try:
        body_text = f"\n\n---------- Forwarded message ---------\n"
        body_text += f"From: {metadata['from']}\n"
        body_text += f"Subject: {metadata['subject']}\n\n"
        body_text += metadata['body']
        
        message = MIMEText(body_text)
        message['to'] = to_email
        message['subject'] = f"Fwd: {metadata['subject']}"
        
        raw = base64.urlsafe_b64encode(message.as_bytes()).decode('utf-8')
        gmail.users().messages().send(userId='me', body={'raw': raw}).execute()
    except Exception as e:
        print(f"Forward failed: {e}")


def create_draft(gmail, message_id: str, thread_id: str, metadata: Dict, reply_body: str):
    """Create a draft reply."""
    try:
        message = MIMEText(reply_body)
        message['to'] = metadata['from']
        message['subject'] = f"Re: {metadata['subject']}"
        
        raw = base64.urlsafe_b64encode(message.as_bytes()).decode('utf-8')
        draft = {
            'message': {
                'raw': raw,
                'threadId': thread_id
            }
        }
        
        gmail.users().drafts().create(userId='me', body=draft).execute()
    except Exception as e:
        print(f"Draft creation failed: {e}")


def save_attachments_to_drive(gmail, drive, message_id: str, category: str, sender: str):
    """Save email attachments to Google Drive."""
    try:
        msg = gmail.users().messages().get(userId='me', id=message_id, format='full').execute()
        
        if 'parts' not in msg['payload']:
            return
        
        # Get or create Gmail Attachments folder
        folder_id = get_or_create_drive_folder(drive, "Gmail Attachments", None)
        category_folder_id = get_or_create_drive_folder(drive, category, folder_id)
        
        for part in msg['payload']['parts']:
            if part.get('filename'):
                attachment_id = part['body'].get('attachmentId')
                if attachment_id:
                    # Download attachment
                    att = gmail.users().messages().attachments().get(
                        userId='me',
                        messageId=message_id,
                        id=attachment_id
                    ).execute()
                    
                    file_data = base64.urlsafe_b64decode(att['data'])
                    
                    # Upload to Drive
                    date_str = datetime.now().strftime('%Y-%m-%d')
                    clean_sender = sender.split('@')[0] if '@' in sender else sender
                    filename = f"{date_str}-{clean_sender}-{part['filename']}"
                    
                    from googleapiclient.http import MediaInMemoryUpload
                    
                    file_metadata = {
                        'name': filename,
                        'parents': [category_folder_id]
                    }
                    
                    media = MediaInMemoryUpload(file_data, mimetype=part['mimeType'])
                    
                    drive.files().create(
                        body=file_metadata,
                        media_body=media,
                        fields='id'
                    ).execute()
                    
                    print(f"  -> Saved attachment: {filename}")
    except Exception as e:
        print(f"Attachment save failed: {e}")


def get_or_create_drive_folder(drive, folder_name: str, parent_id: Optional[str]) -> str:
    """Get or create a Drive folder."""
    try:
        query = f"name='{folder_name}' and mimeType='application/vnd.google-apps.folder' and trashed=false"
        if parent_id:
            query += f" and '{parent_id}' in parents"
        
        results = drive.files().list(q=query, spaces='drive', fields='files(id)').execute()
        files = results.get('files', [])
        
        if files:
            return files[0]['id']
        
        # Create folder
        file_metadata = {
            'name': folder_name,
            'mimeType': 'application/vnd.google-apps.folder'
        }
        
        if parent_id:
            file_metadata['parents'] = [parent_id]
        
        folder = drive.files().create(body=file_metadata, fields='id').execute()
        return folder['id']
    except Exception as e:
        print(f"Folder creation failed: {e}")
        return None


@app.local_entrypoint()
def main():
    """Local entry point for testing."""
    print("Running AI Email Bot...")
    result = process_emails.remote()
    print(f"\nResult: {result}")


if __name__ == "__main__":
    print("AI Email Bot - Simplified Version")
    print("Deploy: python -m modal deploy execution/ai_email_bot_simple.py")
    print("Run: python -m modal run execution/ai_email_bot_simple.py")
