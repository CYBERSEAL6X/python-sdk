# Security Policy

CyberSeal6x treats API credentials, prompt content, scan metadata, and vulnerability reports as sensitive security information.

## Supported Versions

| Version | Supported          |
| ------- | ------------------ |
| 1.1.x   | :white_check_mark: |
| 1.0.x   | :white_check_mark:* |
| < 1.0   | :x:                |

*Legacy 1.0.x support is limited by compatibility; version 1.1.0+ is
recommended for current API response mappings and key formats.

## Reporting a Vulnerability

**Please DO NOT report security vulnerabilities through public GitHub issues.**

Instead, please report them via email to: **security@cyberseal6x.com**

### What to Include

Please include:
- Description of the vulnerability
- Steps to reproduce
- Potential impact
- Suggested fix (if any)

### Response Time

- **Initial acknowledgement:** Target within 24 hours
- **Status update:** Target within 72 hours
- **Fix timeline:** Depends on severity
  - Critical: 24-48 hours
  - High: 1 week
  - Medium: 2 weeks
  - Low: 1 month

### Security Best Practices

When using this SDK:

1. **Never hardcode API keys**
   ```python
   # ❌ DON'T
   client = CyberSeal(api_key="cs6x_live_12345...")
   
   # ✅ DO
   import os
   client = CyberSeal(api_key=os.environ["CYBERSEAL6X_API_KEY"])
   ```

2. **Use HTTPS only**
   - The default API URL uses HTTPS.
   - Always use HTTPS for deployed services. A custom HTTP URL sends the API
     key and prompts without transport encryption.

3. **Keep SDK updated**
   ```bash
   pip install --upgrade cyberseal6x
   ```

4. **Validate input before scanning**
   - Don't scan empty strings
   - Sanitize user input
   - Set appropriate rate limits

5. **Handle errors securely**
   - Don't expose API keys in logs
   - Don't leak sensitive data in error messages

## Disclosure Policy

- We follow coordinated disclosure
- We'll credit researchers (if desired)
- We'll publish security advisories for confirmed vulnerabilities

## Bug Bounty

We do not currently operate a formal bug bounty or compensation program.
Responsible disclosure is appreciated. Recognition is considered separately
and only when it is appropriate, accurate, and requested.

Thank you for helping keep CyberSeal6x secure! 🔒
