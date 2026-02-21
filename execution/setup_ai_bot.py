"""
Setup Script for AI Email Bot Deployment

Helps set up Modal secrets and test the system before deployment.
"""

import os
import sys
from dotenv import load_dotenv

def main():
    print("="*70)
    print("AI Email Bot - Deployment Setup")
    print("="*70)
    
    # Load .env file
    load_dotenv()
    
    openai_key = os.getenv('CHATGPT_API_KEY')
    
    if not openai_key:
        print("\n❌ Error: CHATGPT_API_KEY not found in .env file")
        print("Please add your OpenAI API key to the .env file")
        return
    
    print("\n[OK] Found OpenAI API key in .env file")
    
    print("\n" + "="*70)
    print("STEP 1: Create OpenAI API Key Secret in Modal")
    print("="*70)
    print("\n1. Go to: https://modal.com/secrets")
    print("2. Click 'Create Secret'")
    print("3. Choose 'Custom'")
    print("4. Name: openai-api-key")
    print("5. Add key: OPENAI_API_KEY")
    print(f"6. Value: {openai_key}")
    print("7. Click 'Create'")
    
    print("\n" + "="*70)
    print("STEP 2: Update gmail_instructions.md")
    print("="*70)
    print("\nEdit directives/gmail_instructions.md and update:")
    print("- Ignore Senders: Add your email addresses")
    print("- Forwarding Rules: Add accounting email address")
    
    print("\n" + "="*70)
    print("STEP 3: Test Local Modules")
    print("="*70)
    print("\nRun these commands to test each module:")
    print("  python execution/gmail_client.py")
    print("  python execution/drive_client.py")
    print("  python execution/ai_classifier.py")
    print("  python execution/directive_loader.py")
    
    print("\n" + "="*70)
    print("STEP 4: Deploy to Modal")
    print("="*70)
    print("\nOnce secrets are created and directives are updated:")
    print("  python -m modal deploy execution/ai_email_bot.py")
    
    print("\n" + "="*70)
    print("STEP 5: Monitor Logs")
    print("="*70)
    print("\nAfter deployment, monitor the bot:")
    print("  python -m modal app logs ai-email-bot")
    print("\nOr visit: https://modal.com/apps")
    
    print("\n" + "="*70)
    print("Ready to proceed!")
    print("="*70 + "\n")


if __name__ == "__main__":
    main()
