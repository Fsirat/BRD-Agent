# Google OAuth Setup Guide

## What's Been Done

1. ✓ Renamed your credentials file to `credentials.json`
2. ✓ Created `execution/google_auth.py` - OAuth authentication script
3. ✓ Updated `execution/requirements.txt` with Google API dependencies

## Next Steps

### 1. Install Python Dependencies

Your Python installation appears to be missing `pip`. Here are your options:

**Option A: Install pip (Recommended)**
```powershell
# Download get-pip.py
curl https://bootstrap.pypa.io/get-pip.py -o get-pip.py

# Install pip
python get-pip.py

# Then install dependencies
pip install -r execution/requirements.txt
```

**Option B: Use a different Python installation**
If you have Anaconda or another Python distribution:
```powershell
conda install google-auth google-auth-oauthlib google-auth-httplib2 google-api-python-client python-dotenv
```

**Option C: Manual installation**
Install each package individually using your Python package manager.

### 2. Run Authentication

Once dependencies are installed, run:
```powershell
python execution/google_auth.py
```

This will:
1. Open a browser window for Google OAuth
2. Ask you to select your Google account
3. Request permissions for Gmail, Drive, and Sheets
4. Save authentication token to `token.pickle`

### 3. Verify Connection

The script will automatically test connections to:
- Gmail API
- Google Drive API  
- Google Sheets API

You should see output like:
```
Testing Gmail API...
✓ Gmail connected successfully!
  Email: your.email@gmail.com
  Total messages: 1234

Testing Google Drive API...
✓ Google Drive connected successfully!
  User: Your Name
  Email: your.email@gmail.com

Testing Google Sheets API...
✓ Google Sheets connected successfully!

All connections successful! ✓
```

## Files Created

- `credentials.json` - Your OAuth client credentials (already in place)
- `token.pickle` - Will be created after first authentication
- `execution/google_auth.py` - Authentication helper script

## Scopes Enabled

The authentication includes these permissions:
- **Gmail**: Read, send, and modify emails
- **Drive**: Full access to files created by this app
- **Sheets**: Create and edit spreadsheets

## Troubleshooting

**Browser doesn't open?**
- Check firewall settings
- Try running as administrator

**Authentication fails?**
- Verify `credentials.json` is in the project root
- Check that OAuth consent screen is configured in Google Cloud Console
- Ensure your email is added as a test user (if app is in testing mode)

**Import errors?**
- Verify all dependencies are installed: `pip list | findstr google`
