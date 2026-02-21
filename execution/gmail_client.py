"""
Gmail Client Module

Handles all Gmail API operations including:
- Fetching emails with filters
- Label management
- Email actions (read, archive, forward, draft)
- Attachment handling
"""

import os
import base64
import pickle
from datetime import datetime, timedelta
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from typing import List, Dict, Optional, Tuple
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError


class GmailClient:
    """Gmail API client for email operations."""
    
    def __init__(self, credentials: Credentials):
        """Initialize Gmail client with credentials."""
        self.service = build('gmail', 'v1', credentials=credentials)
        self.user_id = 'me'
    
    def get_all_labels(self) -> List[Dict[str, str]]:
        """
        Fetch all Gmail labels.
        
        Returns:
            List of dicts with 'id' and 'name' keys
        """
        try:
            results = self.service.users().labels().list(userId=self.user_id).execute()
            labels = results.get('labels', [])
            return [{'id': label['id'], 'name': label['name']} for label in labels]
        except HttpError as error:
            print(f'Error fetching labels: {error}')
            return []
    
    def get_or_create_label(self, label_name: str) -> Optional[str]:
        """
        Get label ID by name, create if doesn't exist.
        
        Args:
            label_name: Name of the label
            
        Returns:
            Label ID or None if error
        """
        try:
            # Check if label exists
            labels = self.get_all_labels()
            for label in labels:
                if label['name'].lower() == label_name.lower():
                    return label['id']
            
            # Create new label
            label_object = {
                'name': label_name,
                'labelListVisibility': 'labelShow',
                'messageListVisibility': 'show'
            }
            created_label = self.service.users().labels().create(
                userId=self.user_id,
                body=label_object
            ).execute()
            
            print(f"Created label: {label_name} (ID: {created_label['id']})")
            return created_label['id']
            
        except HttpError as error:
            print(f'Error creating label {label_name}: {error}')
            return None
    
    def fetch_unprocessed_emails(
        self,
        processed_label_id: str,
        ignore_senders: List[str],
        minutes_back: int = 20
    ) -> List[Dict]:
        """
        Fetch emails that haven't been processed yet.
        
        Args:
            processed_label_id: ID of "AI Processed" label
            ignore_senders: List of email addresses to ignore
            minutes_back: How many minutes back to search
            
        Returns:
            List of email message objects
        """
        try:
            # Calculate timestamp for query
            time_ago = datetime.now() - timedelta(minutes=minutes_back)
            timestamp = int(time_ago.timestamp())
            
            # Build query
            query_parts = [
                "in:inbox",
                f"-label:{processed_label_id}"
            ]
            
            # Add ignore senders
            for sender in ignore_senders:
                query_parts.append(f"-from:{sender}")
            
            # Add time filter
            query_parts.append(f"after:{timestamp}")
            
            query = " ".join(query_parts)
            
            print(f"Gmail query: {query}")
            
            # Fetch messages
            results = self.service.users().messages().list(
                userId=self.user_id,
                q=query
            ).execute()
            
            messages = results.get('messages', [])
            
            if not messages:
                return []
            
            # Fetch full message details
            full_messages = []
            for msg in messages:
                full_msg = self.service.users().messages().get(
                    userId=self.user_id,
                    id=msg['id'],
                    format='full'
                ).execute()
                full_messages.append(full_msg)
            
            return full_messages
            
        except HttpError as error:
            print(f'Error fetching emails: {error}')
            return []
    
    def get_email_metadata(self, message: Dict) -> Dict[str, str]:
        """
        Extract metadata from email message.
        
        Args:
            message: Gmail message object
            
        Returns:
            Dict with subject, from, to, date, body
        """
        headers = message['payload']['headers']
        
        metadata = {
            'id': message['id'],
            'thread_id': message['threadId'],
            'subject': '',
            'from': '',
            'to': '',
            'date': '',
            'body': '',
            'snippet': message.get('snippet', '')
        }
        
        # Extract headers
        for header in headers:
            name = header['name'].lower()
            if name == 'subject':
                metadata['subject'] = header['value']
            elif name == 'from':
                metadata['from'] = header['value']
            elif name == 'to':
                metadata['to'] = header['value']
            elif name == 'date':
                metadata['date'] = header['value']
        
        # Extract body
        metadata['body'] = self._get_email_body(message['payload'])
        
        return metadata
    
    def _get_email_body(self, payload: Dict) -> str:
        """Extract email body from payload."""
        body = ""
        
        if 'parts' in payload:
            for part in payload['parts']:
                if part['mimeType'] == 'text/plain':
                    if 'data' in part['body']:
                        body = base64.urlsafe_b64decode(part['body']['data']).decode('utf-8')
                        break
                elif part['mimeType'] == 'text/html' and not body:
                    if 'data' in part['body']:
                        body = base64.urlsafe_b64decode(part['body']['data']).decode('utf-8')
        else:
            if 'data' in payload['body']:
                body = base64.urlsafe_b64decode(payload['body']['data']).decode('utf-8')
        
        return body
    
    def apply_label(self, message_id: str, label_id: str) -> bool:
        """
        Apply label to message.
        
        Args:
            message_id: Gmail message ID
            label_id: Label ID to apply
            
        Returns:
            True if successful
        """
        try:
            self.service.users().messages().modify(
                userId=self.user_id,
                id=message_id,
                body={'addLabelIds': [label_id]}
            ).execute()
            return True
        except HttpError as error:
            print(f'Error applying label: {error}')
            return False
    
    def mark_as_read(self, message_id: str) -> bool:
        """Mark message as read."""
        try:
            self.service.users().messages().modify(
                userId=self.user_id,
                id=message_id,
                body={'removeLabelIds': ['UNREAD']}
            ).execute()
            return True
        except HttpError as error:
            print(f'Error marking as read: {error}')
            return False
    
    def archive_email(self, message_id: str) -> bool:
        """Archive email (remove from inbox)."""
        try:
            self.service.users().messages().modify(
                userId=self.user_id,
                id=message_id,
                body={'removeLabelIds': ['INBOX']}
            ).execute()
            return True
        except HttpError as error:
            print(f'Error archiving email: {error}')
            return False
    
    def forward_email(
        self,
        message_id: str,
        to_email: str,
        include_attachments: bool = True
    ) -> bool:
        """
        Forward email to another address.
        
        Args:
            message_id: Gmail message ID
            to_email: Recipient email address
            include_attachments: Whether to include attachments
            
        Returns:
            True if successful
        """
        try:
            # Get original message
            original = self.service.users().messages().get(
                userId=self.user_id,
                id=message_id,
                format='full'
            ).execute()
            
            metadata = self.get_email_metadata(original)
            
            # Create forward message
            message = MIMEMultipart()
            message['to'] = to_email
            message['subject'] = f"Fwd: {metadata['subject']}"
            
            # Add body
            body_text = f"\n\n---------- Forwarded message ---------\n"
            body_text += f"From: {metadata['from']}\n"
            body_text += f"Date: {metadata['date']}\n"
            body_text += f"Subject: {metadata['subject']}\n\n"
            body_text += metadata['body']
            
            message.attach(MIMEText(body_text, 'plain'))
            
            # TODO: Add attachment handling if include_attachments is True
            
            # Send message
            raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode('utf-8')
            self.service.users().messages().send(
                userId=self.user_id,
                body={'raw': raw_message}
            ).execute()
            
            print(f"Forwarded email to {to_email}")
            return True
            
        except HttpError as error:
            print(f'Error forwarding email: {error}')
            return False
    
    def create_draft_reply(
        self,
        message_id: str,
        thread_id: str,
        reply_body: str
    ) -> bool:
        """
        Create a draft reply to an email.
        
        Args:
            message_id: Original message ID
            thread_id: Thread ID
            reply_body: Body of the reply
            
        Returns:
            True if successful
        """
        try:
            # Get original message
            original = self.service.users().messages().get(
                userId=self.user_id,
                id=message_id,
                format='full'
            ).execute()
            
            metadata = self.get_email_metadata(original)
            
            # Create reply
            message = MIMEText(reply_body)
            message['to'] = metadata['from']
            message['subject'] = f"Re: {metadata['subject']}"
            message['In-Reply-To'] = message_id
            message['References'] = message_id
            
            # Create draft
            raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode('utf-8')
            draft = {
                'message': {
                    'raw': raw_message,
                    'threadId': thread_id
                }
            }
            
            self.service.users().drafts().create(
                userId=self.user_id,
                body=draft
            ).execute()
            
            print(f"Created draft reply for: {metadata['subject']}")
            return True
            
        except HttpError as error:
            print(f'Error creating draft: {error}')
            return False
    
    def get_attachments(self, message_id: str) -> List[Dict]:
        """
        Get list of attachments from message.
        
        Args:
            message_id: Gmail message ID
            
        Returns:
            List of attachment info dicts
        """
        try:
            message = self.service.users().messages().get(
                userId=self.user_id,
                id=message_id,
                format='full'
            ).execute()
            
            attachments = []
            
            if 'parts' in message['payload']:
                for part in message['payload']['parts']:
                    if part.get('filename'):
                        attachment_id = part['body'].get('attachmentId')
                        if attachment_id:
                            attachments.append({
                                'id': attachment_id,
                                'filename': part['filename'],
                                'mimeType': part['mimeType'],
                                'size': part['body'].get('size', 0)
                            })
            
            return attachments
            
        except HttpError as error:
            print(f'Error getting attachments: {error}')
            return []
    
    def download_attachment(
        self,
        message_id: str,
        attachment_id: str
    ) -> Optional[bytes]:
        """
        Download attachment data.
        
        Args:
            message_id: Gmail message ID
            attachment_id: Attachment ID
            
        Returns:
            Attachment data as bytes or None
        """
        try:
            attachment = self.service.users().messages().attachments().get(
                userId=self.user_id,
                messageId=message_id,
                id=attachment_id
            ).execute()
            
            data = attachment['data']
            file_data = base64.urlsafe_b64decode(data)
            return file_data
            
        except HttpError as error:
            print(f'Error downloading attachment: {error}')
            return None


if __name__ == "__main__":
    # Test script
    import sys
    sys.path.append(os.path.dirname(os.path.dirname(__file__)))
    
    # Load credentials
    token_file = 'token.pickle'
    if os.path.exists(token_file):
        with open(token_file, 'rb') as token:
            creds = pickle.load(token)
        
        client = GmailClient(creds)
        
        # Test: Get all labels
        print("\n=== Testing Label Fetching ===")
        labels = client.get_all_labels()
        print(f"Found {len(labels)} labels:")
        for label in labels[:10]:  # Show first 10
            print(f"  - {label['name']} (ID: {label['id']})")
        
        # Test: Create AI Processed label
        print("\n=== Testing Label Creation ===")
        ai_label_id = client.get_or_create_label("AI Processed")
        print(f"AI Processed label ID: {ai_label_id}")
    else:
        print("Error: token.pickle not found. Run google_auth.py first.")
