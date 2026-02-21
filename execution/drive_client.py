"""
Google Drive Client Module

Handles all Google Drive API operations including:
- Folder management
- File uploads
- Attachment storage with organized structure
"""

import os
import pickle
from typing import Optional, List, Dict
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaInMemoryUpload
from datetime import datetime


class DriveClient:
    """Google Drive API client for file operations."""
    
    def __init__(self, credentials: Credentials):
        """Initialize Drive client with credentials."""
        self.service = build('drive', 'v3', credentials=credentials)
        self.root_folder_name = "Gmail Attachments"
        self.root_folder_id = None
    
    def get_or_create_folder(self, folder_name: str, parent_id: Optional[str] = None) -> Optional[str]:
        """
        Get folder ID by name, create if doesn't exist.
        
        Args:
            folder_name: Name of the folder
            parent_id: Parent folder ID (None for root)
            
        Returns:
            Folder ID or None if error
        """
        try:
            # Search for existing folder
            query = f"name='{folder_name}' and mimeType='application/vnd.google-apps.folder' and trashed=false"
            if parent_id:
                query += f" and '{parent_id}' in parents"
            
            results = self.service.files().list(
                q=query,
                spaces='drive',
                fields='files(id, name)'
            ).execute()
            
            files = results.get('files', [])
            
            if files:
                return files[0]['id']
            
            # Create new folder
            file_metadata = {
                'name': folder_name,
                'mimeType': 'application/vnd.google-apps.folder'
            }
            
            if parent_id:
                file_metadata['parents'] = [parent_id]
            
            folder = self.service.files().create(
                body=file_metadata,
                fields='id'
            ).execute()
            
            print(f"Created folder: {folder_name} (ID: {folder['id']})")
            return folder['id']
            
        except HttpError as error:
            print(f'Error with folder {folder_name}: {error}')
            return None
    
    def ensure_folder_structure(self, categories: List[str]) -> Dict[str, str]:
        """
        Ensure Gmail Attachments folder structure exists.
        
        Args:
            categories: List of category names
            
        Returns:
            Dict mapping category names to folder IDs
        """
        # Get or create root folder
        self.root_folder_id = self.get_or_create_folder(self.root_folder_name)
        
        if not self.root_folder_id:
            print("Error: Could not create root folder")
            return {}
        
        # Create category subfolders
        folder_map = {}
        for category in categories:
            folder_id = self.get_or_create_folder(category, self.root_folder_id)
            if folder_id:
                folder_map[category] = folder_id
        
        # Always ensure Misc folder exists
        if 'Misc' not in folder_map:
            misc_id = self.get_or_create_folder('Misc', self.root_folder_id)
            if misc_id:
                folder_map['Misc'] = misc_id
        
        return folder_map
    
    def upload_attachment(
        self,
        file_data: bytes,
        filename: str,
        mime_type: str,
        category: str,
        sender_email: str,
        folder_map: Dict[str, str]
    ) -> Optional[str]:
        """
        Upload attachment to Drive with organized naming.
        
        Args:
            file_data: File content as bytes
            filename: Original filename
            mime_type: MIME type of file
            category: Email category
            sender_email: Sender's email address
            folder_map: Dict mapping categories to folder IDs
            
        Returns:
            File ID or None if error
        """
        try:
            # Get folder ID (fallback to Misc if category not found)
            folder_id = folder_map.get(category, folder_map.get('Misc'))
            
            if not folder_id:
                print(f"Error: No folder found for category {category}")
                return None
            
            # Create filename with date and sender
            date_str = datetime.now().strftime('%Y-%m-%d')
            # Clean sender email (remove special chars)
            clean_sender = sender_email.replace('<', '').replace('>', '').split()[0]
            new_filename = f"{date_str}-{clean_sender}-{filename}"
            
            # Upload file
            file_metadata = {
                'name': new_filename,
                'parents': [folder_id]
            }
            
            media = MediaInMemoryUpload(
                file_data,
                mimetype=mime_type,
                resumable=True
            )
            
            file = self.service.files().create(
                body=file_metadata,
                media_body=media,
                fields='id, name, webViewLink'
            ).execute()
            
            print(f"Uploaded: {new_filename} to {category} folder")
            print(f"  Link: {file.get('webViewLink')}")
            
            return file['id']
            
        except HttpError as error:
            print(f'Error uploading {filename}: {error}')
            return None
    
    def list_files_in_folder(self, folder_id: str, max_results: int = 10) -> List[Dict]:
        """
        List files in a folder.
        
        Args:
            folder_id: Folder ID
            max_results: Maximum number of files to return
            
        Returns:
            List of file info dicts
        """
        try:
            results = self.service.files().list(
                q=f"'{folder_id}' in parents and trashed=false",
                pageSize=max_results,
                fields="files(id, name, mimeType, createdTime, webViewLink)"
            ).execute()
            
            return results.get('files', [])
            
        except HttpError as error:
            print(f'Error listing files: {error}')
            return []


if __name__ == "__main__":
    # Test script
    import sys
    sys.path.append(os.path.dirname(os.path.dirname(__file__)))
    
    # Load credentials
    token_file = 'token.pickle'
    if os.path.exists(token_file):
        with open(token_file, 'rb') as token:
            creds = pickle.load(token)
        
        client = DriveClient(creds)
        
        # Test: Create folder structure
        print("\n=== Testing Folder Structure ===")
        categories = ['Personal', 'Social', 'Promotional', 'Accounting', 'Sales', 'Recruitment']
        folder_map = client.ensure_folder_structure(categories)
        
        print(f"\nCreated {len(folder_map)} folders:")
        for category, folder_id in folder_map.items():
            print(f"  - {category}: {folder_id}")
        
        # Test: List files in Misc folder
        if 'Misc' in folder_map:
            print("\n=== Files in Misc Folder ===")
            files = client.list_files_in_folder(folder_map['Misc'])
            if files:
                for file in files:
                    print(f"  - {file['name']}")
            else:
                print("  (empty)")
    else:
        print("Error: token.pickle not found. Run google_auth.py first.")
