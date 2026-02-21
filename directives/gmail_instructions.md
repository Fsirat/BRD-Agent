# Gmail Instructions

This file contains operational rules for the AI Email Bot.
The bot re-reads this file at the start of every execution.

## Forwarding Rules

Forward emails from these categories to specific addresses:

- Accounting: accounting@example.com

## Ignore Senders

Never process emails from these addresses (prevents loops):

- your-email@gmail.com
- your-other-email@example.com

## Special Rules

- Always save attachments to Google Drive
- Mark all processed emails with "AI Processed" label
- Use exponential backoff for API errors (1s, 2s, 4s)
- Default to "Misc" category after 3 classification failures

## Action Matrix

| Category | Actions |
|----------|---------|
| Social | Mark read → Archive → Save attachments |
| Promotional | Mark read → Archive → Save attachments |
| Accounting | Forward to accounting email → Save attachments |
| Personal | Generate AI draft reply → Save attachments |
| Primary | Generate AI draft reply → Save attachments |
| Sales | Apply label → Save attachments |
| Recruitment | Apply label → Save attachments |
| Misc | Apply label → Save attachments |

## Notes

- Update the "Ignore Senders" section with your actual email addresses
- Update the "Accounting" forwarding email with the correct address
- You can add more forwarding rules as needed
- The bot will automatically create missing Drive folders
