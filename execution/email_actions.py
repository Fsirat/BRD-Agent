"""
Email Actions Module

Handles different actions for classified emails:
- Social/Promotional: Archive
- Accounting: Forward
- Personal: Generate draft
- Misc/Sales/Recruitment: Label only
"""

from typing import Dict, List, Optional
from gmail_client import GmailClient
from drive_client import DriveClient
from ai_classifier import AIClassifier


class EmailActionHandler:
    """Handles actions for different email categories."""
    
    def __init__(
        self,
        gmail_client: GmailClient,
        drive_client: DriveClient,
        ai_classifier: AIClassifier,
        folder_map: Dict[str, str]
    ):
        """
        Initialize action handler.
        
        Args:
            gmail_client: Gmail API client
            drive_client: Drive API client
            ai_classifier: AI classifier
            folder_map: Category to Drive folder ID mapping
        """
        self.gmail = gmail_client
        self.drive = drive_client
        self.ai = ai_classifier
        self.folder_map = folder_map
    
    def save_attachments_to_drive(
        self,
        message_id: str,
        category: str,
        sender_email: str
    ) -> int:
        """
        Save all attachments from email to Drive.
        
        Args:
            message_id: Gmail message ID
            category: Email category
            sender_email: Sender's email
            
        Returns:
            Number of attachments saved
        """
        attachments = self.gmail.get_attachments(message_id)
        
        if not attachments:
            return 0
        
        saved_count = 0
        
        for attachment in attachments:
            # Download attachment
            file_data = self.gmail.download_attachment(message_id, attachment['id'])
            
            if file_data:
                # Upload to Drive
                file_id = self.drive.upload_attachment(
                    file_data,
                    attachment['filename'],
                    attachment['mimeType'],
                    category,
                    sender_email,
                    self.folder_map
                )
                
                if file_id:
                    saved_count += 1
        
        print(f"Saved {saved_count}/{len(attachments)} attachments to Drive")
        return saved_count
    
    def handle_social_promotional(
        self,
        message_id: str,
        metadata: Dict,
        category: str
    ) -> bool:
        """
        Handle Social/Promotional emails: Mark read + Archive.
        
        Args:
            message_id: Gmail message ID
            metadata: Email metadata
            category: Email category
            
        Returns:
            True if successful
        """
        print(f"\n[{category}] Processing: {metadata['subject']}")
        
        # Save attachments
        self.save_attachments_to_drive(message_id, category, metadata['from'])
        
        # Mark as read
        self.gmail.mark_as_read(message_id)
        
        # Archive
        success = self.gmail.archive_email(message_id)
        
        if success:
            print(f"  ✓ Archived")
        
        return success
    
    def handle_accounting(
        self,
        message_id: str,
        metadata: Dict,
        forward_to_email: str
    ) -> bool:
        """
        Handle Accounting emails: Forward with attachments.
        
        Args:
            message_id: Gmail message ID
            metadata: Email metadata
            forward_to_email: Email to forward to
            
        Returns:
            True if successful
        """
        print(f"\n[Accounting] Processing: {metadata['subject']}")
        
        # Save attachments to Drive
        self.save_attachments_to_drive(message_id, 'Accounting', metadata['from'])
        
        # Forward email
        success = self.gmail.forward_email(
            message_id,
            forward_to_email,
            include_attachments=True
        )
        
        if success:
            print(f"  ✓ Forwarded to {forward_to_email}")
        
        return success
    
    def handle_personal(
        self,
        message_id: str,
        thread_id: str,
        metadata: Dict
    ) -> bool:
        """
        Handle Personal emails: Generate AI draft reply.
        
        Args:
            message_id: Gmail message ID
            thread_id: Thread ID
            metadata: Email metadata
            
        Returns:
            True if successful
        """
        print(f"\n[Personal] Processing: {metadata['subject']}")
        
        # Save attachments
        self.save_attachments_to_drive(message_id, 'Personal', metadata['from'])
        
        # Generate draft reply
        draft_body = self.ai.generate_draft_reply(
            metadata['subject'],
            metadata['from'],
            metadata['body']
        )
        
        if draft_body:
            success = self.gmail.create_draft_reply(
                message_id,
                thread_id,
                draft_body
            )
            
            if success:
                print(f"  ✓ Created draft reply")
            
            return success
        else:
            print(f"  ✗ Failed to generate draft")
            return False
    
    def handle_misc(
        self,
        message_id: str,
        metadata: Dict,
        category: str,
        label_id: str
    ) -> bool:
        """
        Handle Misc/Sales/Recruitment: Apply label only.
        
        Args:
            message_id: Gmail message ID
            metadata: Email metadata
            category: Email category
            label_id: Label ID to apply
            
        Returns:
            True if successful
        """
        print(f"\n[{category}] Processing: {metadata['subject']}")
        
        # Save attachments
        self.save_attachments_to_drive(message_id, category, metadata['from'])
        
        # Apply label
        success = self.gmail.apply_label(message_id, label_id)
        
        if success:
            print(f"  ✓ Applied label")
        
        return success
    
    def process_email(
        self,
        message: Dict,
        category: str,
        label_map: Dict[str, str],
        forwarding_rules: Dict[str, str]
    ) -> bool:
        """
        Process email based on category.
        
        Args:
            message: Gmail message object
            category: Classified category
            label_map: Category to label ID mapping
            forwarding_rules: Category to forward email mapping
            
        Returns:
            True if successful
        """
        message_id = message['id']
        thread_id = message['threadId']
        metadata = self.gmail.get_email_metadata(message)
        
        success = False
        
        # Route to appropriate handler
        if category in ['Social', 'Promotional']:
            success = self.handle_social_promotional(message_id, metadata, category)
        
        elif category == 'Accounting':
            forward_email = forwarding_rules.get('Accounting', '')
            if forward_email:
                success = self.handle_accounting(message_id, metadata, forward_email)
            else:
                print(f"Warning: No forwarding email for Accounting")
                success = self.handle_misc(message_id, metadata, category, label_map.get(category, ''))
        
        elif category in ['Personal', 'Primary']:
            success = self.handle_personal(message_id, thread_id, metadata)
        
        else:  # Misc, Sales, Recruitment, etc.
            label_id = label_map.get(category, '')
            if label_id:
                success = self.handle_misc(message_id, metadata, category, label_id)
            else:
                print(f"Warning: No label ID for {category}")
                success = True  # Still mark as processed
        
        return success


if __name__ == "__main__":
    print("Email Action Handler Module")
    print("This module is imported by the main bot script.")
