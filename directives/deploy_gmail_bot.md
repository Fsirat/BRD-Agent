# Directive: Deploy Gmail Bot to Modal

## Goal
Deploy a Gmail bot to Modal.com that fetches recent email subjects on a 15-minute schedule.

## Inputs
- `credentials.json` - Google OAuth credentials (already in project root)
- `token.pickle` - Google OAuth token (already in project root)
- Modal.com account (user already has this)

## Tools/Scripts
- `execution/gmail_bot.py` - Main Gmail bot script
- Modal CLI - For authentication and deployment

## Process

### 1. Authenticate with Modal
```bash
python -m modal setup
```
- A browser window will open
- Log in to your Modal account
- Authorize the connection
- Modal will save credentials locally to `~/.modal.toml`

**Expected Output**: `✓ Initialized token.`

### 2. Create Modal Secret for Gmail Credentials

You need to convert `token.pickle` to base64 and store it in Modal:

```bash
# Convert token.pickle to base64
python -c "import base64; print(base64.b64encode(open('token.pickle', 'rb').read()).decode())"
```

Copy the output, then create the secret in Modal:

**Option A: Via Modal Dashboard (Recommended)**
1. Go to https://modal.com/secrets
2. Click "Create Secret"
3. Name it: `gmail-credentials`
4. Add key: `TOKEN_PICKLE_B64`
5. Paste the base64 string as the value
6. Click "Create"

**Option B: Via CLI**
```bash
modal secret create gmail-credentials TOKEN_PICKLE_B64="<paste-base64-here>"
```

### 3. Test the Bot Locally

Before deploying, test that it works:

```bash
python -m modal run execution/gmail_bot.py
```

**Expected Output**:
- "Testing Gmail connection..."
- List of recent email subjects
- "Successfully processed X emails"

### 4. Deploy to Modal

Deploy the scheduled version:

```bash
python -m modal deploy execution/gmail_bot.py
```

**Expected Output**:
```
✓ Created objects.
├── 🔨 Created function fetch_recent_emails
└── 🔨 Created schedule (runs every 15 minutes)
✓ App deployed! 🎉
```

### 5. Verify Deployment

Check that it's running:

```bash
python -m modal app logs gmail-bot
```

You should see logs from the scheduled runs (every 15 minutes).

**Via Dashboard**:
1. Go to https://modal.com/apps
2. Find "gmail-bot"
3. Click to view logs and execution history

## Outputs
- **Deployed App**: `gmail-bot` running on Modal
- **Schedule**: Runs every 15 minutes
- **Logs**: Available in Modal dashboard showing email subjects

## Edge Cases

### Case 1: Token Expired
**Symptom**: "Token has been expired or revoked" error

**Solution**: 
1. Delete `token.pickle` locally
2. Run `python execution/google_auth.py` to re-authenticate
3. Convert new `token.pickle` to base64
4. Update Modal secret with new value

### Case 2: Secret Not Found
**Symptom**: "Secret 'gmail-credentials' not found"

**Solution**: Make sure you created the secret in Modal dashboard with exact name `gmail-credentials`

### Case 3: Import Errors in Modal
**Symptom**: "ModuleNotFoundError" for Google packages

**Solution**: The image definition in `gmail_bot.py` already includes all dependencies. If issues persist, check Modal logs for specific missing packages.

### Case 4: Rate Limiting
**Symptom**: "User Rate Limit Exceeded" from Gmail API

**Solution**: 
- Default schedule is every 15 minutes (safe for Gmail API limits)
- If needed, change schedule in `gmail_bot.py` to less frequent (e.g., `"0 * * * *"` for hourly)

## Notes

**Schedule Format**: Uses cron syntax
- Every 15 minutes: `"*/15 * * * *"`
- Every hour: `"0 * * * *"`
- Every day at 9 AM: `"0 9 * * *"`
- Every Monday at 9 AM: `"0 9 * * MON"`

**Costs**: 
- Free tier includes $30/month in credits
- This bot uses minimal resources (~$0.001 per run)
- 96 runs/day (every 15 min) ≈ $3/month

**Security**:
- Credentials stored in Modal secrets (encrypted)
- Never committed to version control
- Each user must create their own secrets

---

**Last Updated**: 2026-02-15  
**Updated By**: Agent  
**Changes**: Initial creation for Modal deployment
