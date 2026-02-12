# Email Sending Telegram Bot

A powerful Telegram bot that allows you to send emails directly through Telegram with rich features for composing, previewing, and managing recipients through predefined groups or manual entry.

## Features

✨ **Core Features:**
- 📧 Send emails via Telegram bot interface
- 👥 **Select from predefined receiver groups** (HR, HR+Managers, Testing, etc.)
- ✏️ Manual recipient entry as alternative
- 👥 Add/modify multiple CC recipients
- 📌 Use preset email templates
- ✍️ Compose custom emails
- 📅 **Date selection for leave and work-from-home requests**
- 👀 Preview emails before sending
- ✏️ Edit subject and message body
- 🗑️ Remove CC recipients
- 📨 Automatic email sending via Gmail SMTP
- ⏰ Support for date ranges and single dates

## Setup

### 1. Create a Telegram Bot
- Open Telegram and search for `@BotFather`
- Send `/newbot` and follow the instructions
- Copy the bot token you receive

### 2. Configure Gmail (Email Credentials)
- Enable "2-Step Verification" in your Gmail account
- Generate an "App Password" (for Gmail accounts with 2FA)
- Use this app password in the .env file (NOT your regular Gmail password)

### 3. Customize Receiver Groups (Optional)
Receiver groups are now configured in the `.env` file using JSON format. Edit the `RECEIVER_GROUPS` variable to add your own groups with the following structure:
- `name`: Display name with emoji
- `receiver`: Main recipient email
- `cc`: Array of CC email addresses

Example format (edit in the `.env` file shown in step 4):
```json
{
  "your_group": {
    "name": "📌 Your Group Name",
    "receiver": "main@email.com",
    "cc": ["cc1@email.com", "cc2@email.com"]
  }
}
```

### 4. Environment Variables
Create a `.env` file in the project root with the following content:

```env
BOT_TOKEN=your_telegram_bot_token_here
TELEGRAM_BOT_TOKEN=your_telegram_bot_token_here
EMAIL_ADDRESS=your_email@gmail.com
EMAIL_PASSWORD=your_gmail_app_password_here
ALLOWED_USER_ID=your_telegram_user_id

# Receiver Groups Configuration (JSON format)
RECEIVER_GROUPS={"hr_managers":{"name":"👥 HR + Managers","receiver":"hr@acodez.in","cc":["jamsheer.k@acodez.in","sanjay.shankar@acodez.in","sanesh.p@acodez.in"]},"hr":{"name":"🤝 HR","receiver":"hr@acodez.in","cc":[]},"testing":{"name":"🧪 Testing Team","receiver":"salmanulharrish.sh@gmail.com","cc":["salmanul.haris@acodez.co.in","salmanul.haris+1@acodez.co.in"]}}
```

**Note:** Replace the example values with your actual credentials and customize the receiver groups as needed.

### 5. Install Dependencies
```bash
pip install -r requirements.txt
```

### 6. Run the Bot
```bash
python bot.py
```

## How to Use

### Starting the Bot:
Simply type any of these to start the bot:
- `hi`
- `hello`
- `hey`
- Or use `/start` command

### Workflow with Groups:
1. Type "hi" to start
2. Click "📧 Send Email"
3. **Select "👥 Select Group"** or "✏️ Manual Entry"
   - **Groups:** Choose a predefined group (automatic main + CC setup)
   - **Manual:** Enter receiver email manually
4. **(Optional)** Modify CC recipients:
   - Add more CCs
   - Remove CCs
5. Select message type:
   - **Use Preset Message** - Choose from templates
   - **Write Custom Message** - Compose your own
6. Preview the email
7. Edit if needed (subject and/or body)
8. Confirm and send!

### Workflow with Manual Entry:
1. Type "hi" to start
2. Click "📧 Send Email"
3. Click "✏️ Manual Entry"
4. Enter the recipient's email address
5. Add CC recipients (optional)
   - Add multiple CC emails
   - Remove emails as needed
6. Follow steps 5-8 from the Groups workflow

### Preset Messages:
- **Leave Request** - Submit leave request with date selection
- **Work From Home (WFH)** - Submit WFH request with date selection
- **Half Day Leave** - Request half day leave with single date
- **Half Day Leave + WFH** - Combine half day leave and WFH with single date

## 📅 Date Selection Feature

When you select a leave or work-from-home related preset message, the bot will ask you to select dates:

**For Multi-day Leaves/WFH:**
1. Choose between "Date Range" (multiple days) or "Single Day"
2. If date range:
   - Enter start date (format: YYYY-MM-DD or DD/MM/YYYY)
   - Enter end date
3. If single day:
   - Enter the date
4. Dates are automatically filled into the email body

**For Half-Day Leaves:**
1. Enter a single date
2. Date is automatically filled into the email body

**Date Format Options:**
- `2026-02-15` (YYYY-MM-DD)
- `15/02/2026` (DD/MM/YYYY)
- `15-02-2026` (DD-MM-YYYY)

## Customizing Groups

Edit `RECEIVER_GROUPS` in `bot.py`:

```python
RECEIVER_GROUPS = {
    'management': {
        'name': '👔 Management',
        'receiver': 'manager@company.com',
        'cc': ['director@company.com', 'ceo@company.com']
    },
    'your_custom_group': {
        'name': '🎯 Custom Group',
        'receiver': 'main@email.com',
        'cc': ['cc1@email.com', 'cc2@email.com', 'cc3@email.com']
    }
}
```

## Technical Details

- **Email Service:** Gmail SMTP (smtp.gmail.com:587)
- **Python Version:** 3.9+
- **Main Libraries:**
  - `python-telegram-bot` - Telegram bot framework
  - `python-dotenv` - Environment variable management
  - `smtplib` - Email sending (built-in)

## Troubleshooting

### "Error: TELEGRAM_BOT_TOKEN not found"
- Ensure your `.env` file has `TELEGRAM_BOT_TOKEN` set correctly

### "Error: EMAIL_ADDRESS or EMAIL_PASSWORD not found"
- Check your `.env` file has both `EMAIL_ADDRESS` and `EMAIL_PASSWORD`
- For Gmail: Use an "App Password" if 2FA is enabled

### "Error sending email: Authentication failed"
- Verify your email credentials
- For Gmail: Generate a new App Password
- Ensure "Less secure apps" is allowed (if not using 2FA)

### "SMTP Connection Error"
- Check your internet connection
- Ensure port 587 is not blocked by firewall

## File Structure
```
bot.py              - Main bot application
.env                - Environment variables (not in git)
requirements.txt    - Python dependencies
README.md           - This file
```

## Future Enhancements

Possible features to add:
- Attachment support
- Dynamic group management via bot
- Email templates management
- Send scheduled emails
- Email history/log
- Multiple email account support
- HTML email formatting
- BCC recipients support
- Group import/export

## Security Notes

⚠️ **Important:**
- Never commit `.env` file to version control
- Use App Passwords instead of actual Gmail passwords
- Keep your bot token confidential
- Consider using environment variables in production
- Update email addresses in RECEIVER_GROUPS as needed


