# AI Email Bot Deployment Guide

## Quick Start

Follow these steps to deploy your AI-powered email assistant:

### 1. Update Configuration

Edit [`directives/gmail_instructions.md`](file:///c:/Users/Rj/OneDrive/Desktop/demo-gmail/directives/gmail_instructions.md):

```markdown
## Ignore Senders
- your-actual-email@gmail.com
- your-other-email@example.com

## Forwarding Rules
- Accounting: accounting@yourcompany.com
```

### 2. Create Modal Secret for OpenAI

Run the setup script:
```bash
python execution/setup_ai_bot.py
```

Then create the secret at https://modal.com/secrets:
- Name: `openai-api-key`
- Key: `OPENAI_API_KEY`
- Value: (your OpenAI API key from .env)

### 3. Test Locally (Optional)

Test individual modules:
```bash
# Test Gmail client
python execution/gmail_client.py

# Test Drive client  
python execution/drive_client.py

# Test AI classifier
python execution/ai_classifier.py
```

### 4. Deploy to Modal

```bash
python -m modal deploy execution/ai_email_bot.py
```

### 5. Monitor

View logs:
```bash
python -m modal app logs ai-email-bot
```

Or visit: https://modal.com/apps

---

## How It Works

### Zero-Duplicate Architecture

1. **Poll** every 60 seconds
2. **Query** for emails:
   - In INBOX
   - Without "AI Processed" label
   - Received in last 20 minutes
   - Not from your own addresses
3. **Process** each email
4. **Mark** with "AI Processed" label
5. Email disappears from next poll ✓

### AI Classification

Uses GPT-4o-mini to classify emails into categories:
- Personal
- Social
- Promotional
- Accounting
- Sales
- Recruitment
- Primary
- Misc

### Actions by Category

| Category | Actions |
|----------|---------|
| Social/Promotional | Mark read → Archive |
| Accounting | Forward to accounting email |
| Personal/Primary | Generate AI draft reply |
| Others | Apply label |
| **All** | Save attachments to Drive |

### Google Drive Integration

Attachments saved to:
```
Gmail Attachments/
├── Personal/
├── Social/
├── Accounting/
├── etc.
```

Filename format: `2026-02-16-sender@email.com-filename.pdf`

---

## Updating Rules

Edit directive files anytime - bot reloads them on every run:

- [`directives/gmail_instructions.md`](file:///c:/Users/Rj/OneDrive/Desktop/demo-gmail/directives/gmail_instructions.md) - Forwarding rules, ignore senders
- [`directives/email_categories.md`](file:///c:/Users/Rj/OneDrive/Desktop/demo-gmail/directives/email_categories.md) - Category definitions
- `directives/gmail_labels.md` - Auto-generated label mappings

No redeployment needed!

---

## Troubleshooting

**Bot not processing emails?**
- Check Modal logs for errors
- Verify both secrets exist (gmail-credentials, openai-api-key)
- Check ignore senders list

**Classification not working?**
- Verify OpenAI API key is valid
- Check OpenAI usage dashboard for quota
- Review category definitions in email_categories.md

**Attachments not saving?**
- Verify "Gmail Attachments" folder exists in Drive
- Check Drive API permissions in credentials

**Emails processed twice?**
- Check "AI Processed" label exists
- Verify label is being applied (check logs)

---

## Cost Estimates

**Modal**: Free tier covers most usage  
**OpenAI**: ~$0.001 per email (gpt-4o-mini)  
**Google APIs**: Free (within quota)

For 100 emails/day: ~$3/month

---

## Next Steps

- Monitor first few runs
- Adjust category definitions as needed
- Add more forwarding rules
- Customize actions per category
