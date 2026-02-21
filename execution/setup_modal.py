"""
Helper script to set up Modal and prepare Gmail credentials.
Handles encoding issues on Windows.
"""

import sys
import os
import base64
import subprocess

# Fix encoding for Windows console
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')


def convert_token_to_base64():
    """Convert token.pickle to base64 for Modal secret."""
    token_file = 'token.pickle'
    
    if not os.path.exists(token_file):
        print(f"Error: {token_file} not found!")
        print("Please run 'python execution/google_auth.py' first to authenticate.")
        return None
    
    with open(token_file, 'rb') as f:
        token_data = f.read()
    
    b64_token = base64.b64encode(token_data).decode('utf-8')
    
    print("\n" + "="*70)
    print("BASE64 ENCODED TOKEN (copy this for Modal secret)")
    print("="*70)
    print(b64_token)
    print("="*70)
    print("\nNext steps:")
    print("1. Go to https://modal.com/secrets")
    print("2. Click 'Create Secret'")
    print("3. Name: gmail-credentials")
    print("4. Add key: TOKEN_PICKLE_B64")
    print("5. Paste the base64 string above as the value")
    print("6. Click 'Create'")
    print("="*70 + "\n")
    
    return b64_token


def setup_modal():
    """Run modal setup command."""
    print("\nRunning Modal setup...")
    print("A browser window will open for authentication.\n")
    
    try:
        # Use subprocess to run modal setup
        result = subprocess.run(
            [sys.executable, '-m', 'modal', 'setup'],
            capture_output=False,
            text=True
        )
        
        if result.returncode == 0:
            print("\nModal setup completed successfully!")
            return True
        else:
            print(f"\nModal setup failed with exit code {result.returncode}")
            return False
            
    except Exception as e:
        print(f"\nError running modal setup: {e}")
        print("\nTry running manually:")
        print("  python -m modal setup")
        return False


def main():
    print("="*70)
    print("Modal Setup Helper for Gmail Bot")
    print("="*70 + "\n")
    
    # Step 1: Convert token
    print("Step 1: Converting token.pickle to base64...")
    b64_token = convert_token_to_base64()
    
    if not b64_token:
        return
    
    # Step 2: Setup Modal
    print("\nStep 2: Setting up Modal authentication...")
    input("Press Enter to continue with Modal setup (browser will open)...")
    
    setup_modal()
    
    print("\n" + "="*70)
    print("Setup complete!")
    print("="*70)
    print("\nNext: Create the Modal secret with the base64 token shown above.")
    print("Then run: python -m modal deploy execution/gmail_bot.py")
    print("="*70 + "\n")


if __name__ == "__main__":
    main()
