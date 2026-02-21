# Directive: [Task Name]

**Status:** Draft  
**Last Updated:** 2026-02-15

## Goal

Clearly state what this directive accomplishes. Be specific about the desired outcome.

Example: "Extract product data from competitor websites and store in Google Sheets for analysis."

## Inputs

What information or resources are required to execute this directive?

- **Input 1:** Description (e.g., "List of URLs to scrape")
- **Input 2:** Description (e.g., "Google Sheet ID for output")
- **Input 3:** Description (e.g., "API credentials from .env")

## Tools/Scripts

Which execution scripts should be used? List them in order of execution.

1. `execution/script_name.py` - Brief description of what it does
2. `execution/another_script.py` - Brief description

## Outputs

What are the expected deliverables?

- **Output 1:** Description (e.g., "Google Sheet with columns: Product, Price, URL, Date")
- **Output 2:** Description (e.g., "Log file in .tmp/ with execution summary")

## Edge Cases & Constraints

Document known issues, limitations, and special handling requirements.

### Rate Limits
- API X: 100 requests/minute
- Implement exponential backoff if rate limited

### Error Handling
- If site returns 404, skip and log
- If authentication fails, alert user immediately

### Data Quality
- Validate all prices are numeric
- Flag missing product names for manual review

### Timing
- Best run during off-peak hours (2-6 AM)
- Full execution takes approximately 15 minutes

## Learnings & Updates

Document improvements discovered through the self-annealing process.

**2026-02-15:** Initial directive created
