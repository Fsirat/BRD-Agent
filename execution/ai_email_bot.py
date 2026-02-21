"""
AI Email Bot - Main Orchestrator

Zero-duplicate polling architecture with AI classification and automated actions.
Polls Gmail every 60 seconds, classifies emails, and takes appropriate actions.
"""

import os
import sys
import pickle
import base64
from datetime import datetime
from typing import Dict, List

# Modal imports
import modal

# These imports will work in Modal container
# Local imports are handled differently to avoid deployment errors

# Modal app setup
app = modal.App("ai-email-bot")

# Create Modal image with all dependencies
image = modal.Image.debian_slim(python_version="3.11").pip_install(
    "google-api-python-client>=2.0.0",
    "google-auth-httplib2>=0.1.0",
    "google-auth-oauthlib>=1.0.0",
    "google-auth>=2.0.0",
    "openai>=1.0.0",
    "python-dotenv>=1.0.0"
)

# Mount execution modules and directives
execution_mount = modal.Mount.from_local_dir(
    local_path=".",
    remote_path="/root",
    condition=lambda pth: pth.endswith(".py") and not pth.startswith("__")
)

directives_mount = modal.Mount.from_local_dir(
    local_path="../directives",
    remote_path="/root/directives"
)

# Modal secrets
gmail_secret = modal.Secret.from_name("gmail-credentials")
openai_secret = modal.Secret.from_name("openai-api-key")


def load_credentials():
    """Load Gmail credentials from Modal secret."""
    token_data = base64.b64decode(os.environ["TOKEN_PICKLE_B64"])
    creds = pickle.loads(token_data)
    return creds


def initialize_label_mapping(gmail_client) -> str:
    """
    Initialize Gmail labels and create gmail_labels.md.
    
    Args:
        gmail_client: Gmail API client
        
    Returns:
        Path to created labels file
    """
    print("\n=== Initializing Label Mapping ===")
    
    # Get all labels
    labels = gmail_client.get_all_labels()
    
    # Create AI Processed label if needed
    ai_label_id = gmail_client.get_or_create_label("AI Processed")
    
    # Generate gmail_labels.md
    labels_content = "# Gmail Labels\n\n"
    labels_content += "Auto-generated mapping of Gmail labels to IDs.\n"
    labels_content += f"Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
    
    # Separate system and custom labels
    system_labels = []
    custom_labels = []
    
    for label in labels:
        if label['id'].startswith('Label_') or label['id'] == ai_label_id:
            custom_labels.append(label)
        else:
            system_labels.append(label)
    
    if system_labels:
        labels_content += "## System Labels\n\n"
        for label in system_labels:
            labels_content += f"- {label['name']}: {label['id']}\n"
        labels_content += "\n"
    
    if custom_labels:
        labels_content += "## Custom Labels\n\n"
        for label in custom_labels:
            labels_content += f"- {label['name']}: {label['id']}\n"
    
    # Write to file
    labels_path = "/root/directives/gmail_labels.md"
    with open(labels_path, 'w', encoding='utf-8') as f:
        f.write(labels_content)
    
    print(f"Created {labels_path} with {len(labels)} labels")
    return labels_path


@app.function(
    image=image,
    mounts=[execution_mount, directives_mount],
    secrets=[gmail_secret, openai_secret],
    schedule=modal.Cron("*/1 * * * *"),  # Every 60 seconds (1 minute)
    timeout=300,  # 5 minutes max
)
def process_emails():
    """
    Main email processing function.
    Runs every 60 seconds to process new emails.
    """
    print(f"\n{'='*70}")
    print(f"AI Email Bot - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*70}\n")
    
    try:
        # Import modules (available in Modal container)
        from gmail_client import GmailClient
        from drive_client import DriveClient
        from ai_classifier import AIClassifier
        from email_actions import EmailActionHandler
        from directive_loader import DirectiveLoader
        
        # Load credentials
        creds = load_credentials()
        
        # Initialize clients
        gmail_client = GmailClient(creds)
        drive_client = DriveClient(creds)
        
        # Get OpenAI API key
        openai_key = os.environ.get("OPENAI_API_KEY")
        if not openai_key:
            print("Error: OPENAI_API_KEY not found in secrets")
            return {"status": "error", "error": "Missing OpenAI API key"}
        
        ai_classifier = AIClassifier(openai_key)
        
        # Initialize label mapping
        initialize_label_mapping(gmail_client)
        
        # Load directives
        print("\n=== Loading Directives ===")
        loader = DirectiveLoader("/root/directives")
        directives = loader.reload_all()
        
        labels = directives['labels']
        instructions = directives['instructions']
        categories = directives['categories']
        
        print(f"Loaded {len(labels)} labels")
        print(f"Loaded {len(instructions.get('forwarding_rules', {}))} forwarding rules")
        print(f"Loaded {len(instructions.get('ignore_senders', []))} ignore senders")
        print(f"Loaded {len(categories.get('definitions', {}))} categories")
        
        # Get AI Processed label ID
        ai_processed_label_id = labels.get("AI Processed")
        if not ai_processed_label_id:
            print("Error: AI Processed label not found")
            return {"status": "error", "error": "AI Processed label missing"}
        
        # Ensure Drive folder structure
        print("\n=== Setting Up Drive Folders ===")
        category_list = loader.get_category_list()
        folder_map = drive_client.ensure_folder_structure(category_list)
        print(f"Ensured {len(folder_map)} Drive folders")
        
        # Initialize action handler
        action_handler = EmailActionHandler(
            gmail_client,
            drive_client,
            ai_classifier,
            folder_map
        )
        
        # Fetch unprocessed emails
        print("\n=== Fetching Unprocessed Emails ===")
        ignore_senders = instructions.get('ignore_senders', [])
        
        messages = gmail_client.fetch_unprocessed_emails(
            ai_processed_label_id,
            ignore_senders,
            minutes_back=20
        )
        
        if not messages:
            print("No new emails to process")
            return {"status": "success", "processed": 0}
        
        print(f"Found {len(messages)} unprocessed emails")
        
        # Process each email
        processed_count = 0
        failed_count = 0
        
        for i, message in enumerate(messages, 1):
            try:
                print(f"\n{'='*70}")
                print(f"Processing Email {i}/{len(messages)}")
                print(f"{'='*70}")
                
                # Get metadata
                metadata = gmail_client.get_email_metadata(message)
                print(f"Subject: {metadata['subject']}")
                print(f"From: {metadata['from']}")
                
                # Classify email
                print("\n--- AI Classification ---")
                category = ai_classifier.classify_email(
                    metadata['subject'],
                    metadata['from'],
                    metadata['body'],
                    categories.get('definitions', {})
                )
                
                print(f"Category: {category}")
                
                # Process based on category
                print("\n--- Taking Action ---")
                success = action_handler.process_email(
                    message,
                    category,
                    labels,
                    instructions.get('forwarding_rules', {})
                )
                
                if success:
                    # Mark as processed
                    gmail_client.apply_label(message['id'], ai_processed_label_id)
                    print(f"✓ Marked as AI Processed")
                    processed_count += 1
                else:
                    print(f"✗ Processing failed")
                    failed_count += 1
                
            except Exception as e:
                print(f"Error processing email: {e}")
                import traceback
                traceback.print_exc()
                failed_count += 1
        
        # Summary
        print(f"\n{'='*70}")
        print(f"Processing Complete")
        print(f"{'='*70}")
        print(f"Processed: {processed_count}")
        print(f"Failed: {failed_count}")
        print(f"Total: {len(messages)}")
        print(f"{'='*70}\n")
        
        return {
            "status": "success",
            "processed": processed_count,
            "failed": failed_count,
            "total": len(messages),
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        print(f"\nFatal Error: {str(e)}")
        import traceback
        traceback.print_exc()
        return {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }


@app.local_entrypoint()
def main():
    """Local entry point for testing."""
    print("Running AI Email Bot locally...")
    result = process_emails.remote()
    print(f"\nResult: {result}")


if __name__ == "__main__":
    # For local testing
    print("AI Email Bot - Main Orchestrator")
    print("Deploy with: python -m modal deploy execution/ai_email_bot.py")
    print("Run locally with: python -m modal run execution/ai_email_bot.py")
