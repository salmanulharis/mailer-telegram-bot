import os
import json
import smtplib
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes

# Load environment variables from .env file
load_dotenv()

# Get bot token and email credentials from environment
BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
EMAIL_ADDRESS = os.getenv('EMAIL_ADDRESS')
EMAIL_PASSWORD = os.getenv('EMAIL_PASSWORD')

# Load receiver groups from environment
try:
    RECEIVER_GROUPS = json.loads(os.getenv('RECEIVER_GROUPS', '{}'))
except json.JSONDecodeError:
    print("Warning: Invalid RECEIVER_GROUPS format in .env, using default groups")
    RECEIVER_GROUPS = {
        'hr_managers': {
            'name': '👥 HR + Managers',
            'receiver': 'hr@acodez.in',
            'cc': ['jamsheer.k@acodez.in', 'sanjay.shankar@acodez.in', 'sanesh.p@acodez.in']
        },
        'hr': {
            'name': '🤝 HR',
            'receiver': 'hr@acodez.in',
            'cc': []
        },
        'testing': {
            'name': '🧪 Testing Team',
            'receiver': 'salmanulharrish.sh@gmail.com',
            'cc': ['salmanul.haris@acodez.co.in', 'salmanul.haris+1@acodez.co.in']
        }
    }

# Preset messages
PRESET_MESSAGES = {
    'leave_request': {
        'subject': 'Leave Request',
        'body': 'Hi,\n\nI am writing to request leave on [dates][reason].\n\nPlease let me know if you require any further details from my end.\n\nThank you for your understanding.\n\nBest regards,\nSalmanul Haris'
    },
    'wfh': {
        'subject': 'Work From Home Request',
        'body': 'Hi,\n\nI am writing to request to work from home on [dates][reason].\n\nI will be fully available online and will ensure all my tasks are completed as scheduled.\n\nThank you for your understanding.\n\nBest regards,\nSalmanul Haris'
    },
    'half_day': {
        'subject': 'Half Day Leave Request',
        'body': 'Hi,\n\nI am writing to request a half day leave on [date][reason].\n\nI will ensure all my tasks are completed before or after the leave period.\n\nThank you for your understanding.\n\nBest regards,\nSalmanul Haris'
    },
    'half_day_leave_wfh': {
        'subject': 'Half Day Leave + Work From Home Request',
        'body': 'Hi,\n\nI am writing to request a half day leave on [date] and work from home for the rest of the day[reason].\n\nI will be fully available online and will ensure all my tasks are completed as scheduled.\n\nThank you for your understanding.\n\nBest regards,\nSalmanul Haris'
    },
}

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Send a message when the command /start is issued."""
    keyboard = [
        [InlineKeyboardButton("📧 Send Email", callback_data='send_email')],
        [InlineKeyboardButton("❓ Help", callback_data='help')]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        'Welcome to Email Bot! 📧\n\nChoose an option below:',
        reply_markup=reply_markup
    )

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle user messages for email composition."""
    user_message = update.message.text
    user_message_lower = user_message.lower().strip()
    
    # Check if user says "hi" to start the bot
    if user_message_lower in ['hi', 'hello', 'hey', 'start']:
        keyboard = [
            [InlineKeyboardButton("📧 Send Email", callback_data='send_email')],
            [InlineKeyboardButton("❓ Help", callback_data='help')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(
            'Welcome to Email Bot! 📧\n\nChoose an option below:',
            reply_markup=reply_markup
        )
        context.user_data.clear()
        return
    
    # If waiting for receiver email
    if context.user_data.get('waiting_for') == 'receiver_email':
        context.user_data['receiver_email'] = user_message.strip()
        
        keyboard = [
            [InlineKeyboardButton("✅ Add CC", callback_data='add_cc')],
            [InlineKeyboardButton("⏭️ Skip CC", callback_data='skip_cc')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(
            f"✅ Receiver: {user_message.strip()}\n\nDo you want to add CC recipients?",
            reply_markup=reply_markup
        )
        context.user_data['waiting_for'] = None
    
    # If waiting for CC email
    elif context.user_data.get('waiting_for') == 'cc_email':
        if 'cc_recipients' not in context.user_data:
            context.user_data['cc_recipients'] = []
        
        context.user_data['cc_recipients'].append(user_message.strip())
        
        # Build CC list display
        cc_list = '\n'.join([f"• {email}" for email in context.user_data['cc_recipients']])
        
        keyboard = [
            [InlineKeyboardButton("➕ Add More CC", callback_data='add_more_cc')],
            [InlineKeyboardButton("🗑️ Remove Last", callback_data='remove_last_cc')],
            [InlineKeyboardButton("✅ Done with CC", callback_data='done_with_cc')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(
            f"✅ CC Added!\n\nCurrent CC List:\n{cc_list}\n\nWhat would you like to do?",
            reply_markup=reply_markup
        )
        context.user_data['waiting_for'] = None
    
    # If waiting for custom message subject
    elif context.user_data.get('waiting_for') == 'custom_subject':
        context.user_data['email_subject'] = user_message
        
        await update.message.reply_text(
            f"✅ Subject: {user_message}\n\n📝 Now please type the message body:"
        )
        context.user_data['waiting_for'] = 'custom_body'
    
    # If waiting for custom message body
    elif context.user_data.get('waiting_for') == 'custom_body':
        context.user_data['email_body'] = user_message
        
        keyboard = [
            [InlineKeyboardButton("✏️ Edit", callback_data='preview_edit')],
            [InlineKeyboardButton("📧 Send", callback_data='send_email_confirm')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        receiver = context.user_data.get('receiver_email', 'Not set')
        cc_list = context.user_data.get('cc_recipients', [])
        subject = context.user_data.get('email_subject', 'No subject')
        body = context.user_data.get('email_body', 'No body')
        
        cc_text = '\n'.join([f"• {email}" for email in cc_list]) if cc_list else "No CC recipients"
        
        preview = (
            f"📧 **EMAIL PREVIEW** 📧\n\n"
            f"**To:** {receiver}\n"
            f"**CC:** {cc_text}\n"
            f"**Subject:** {subject}\n\n"
            f"**Message:**\n"
            f"─────────────────\n"
            f"{body}\n"
            f"─────────────────"
        )
        
        await update.message.reply_text(
            text=preview,
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )
        context.user_data['waiting_for'] = None
    
    # If waiting for date range start
    elif context.user_data.get('waiting_for') == 'date_range_start':
        context.user_data['date_start'] = user_message.strip()
        
        await update.message.reply_text(
            "📅 Now enter end date (format: YYYY-MM-DD or DD/MM/YYYY):\nExample: 2026-02-20"
        )
        context.user_data['waiting_for'] = 'date_range_end'
    
    # If waiting for date range end
    elif context.user_data.get('waiting_for') == 'date_range_end':
        context.user_data['date_end'] = user_message.strip()
        
        # All date-based presets can have optional reason
        preset_key = context.user_data.get('selected_preset')
        date_requiring_presets = ['leave_request', 'wfh', 'half_day', 'half_day_leave_wfh']
        if preset_key in date_requiring_presets:
            # Ask for reason
            await ask_for_reason(update, context)
        else:
            # Process without reason (shouldn't happen, but failsafe)
            await process_date_preset(update, context)
        context.user_data['waiting_for'] = None
    
    # If waiting for single date
    elif context.user_data.get('waiting_for') == 'date_single':
        context.user_data['date_single'] = user_message.strip()
        
        # All date-based presets can have optional reason
        preset_key = context.user_data.get('selected_preset')
        date_requiring_presets = ['leave_request', 'wfh', 'half_day', 'half_day_leave_wfh']
        if preset_key in date_requiring_presets:
            # Ask for reason
            await ask_for_reason(update, context)
        else:
            # Process without reason (shouldn't happen, but failsafe)
            await process_date_preset(update, context)
        context.user_data['waiting_for'] = None
    
    # If waiting for leave reason
    elif context.user_data.get('waiting_for') == 'leave_reason':
        context.user_data['leave_reason'] = user_message.strip()
        await process_date_preset_with_reason(update.message, context)
        context.user_data['waiting_for'] = None
    
    # If editing subject
    elif context.user_data.get('waiting_for') == 'edit_subject_text':
        context.user_data['email_subject'] = user_message
        await update.message.reply_text(
            f"✅ Subject updated: {user_message}"
        )
        
        keyboard = [
            [InlineKeyboardButton("✏️ Edit", callback_data='preview_edit')],
            [InlineKeyboardButton("📧 Send", callback_data='send_email_confirm')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        receiver = context.user_data.get('receiver_email', 'Not set')
        cc_list = context.user_data.get('cc_recipients', [])
        subject = context.user_data.get('email_subject', 'No subject')
        body = context.user_data.get('email_body', 'No body')
        
        cc_text = '\n'.join([f"• {email}" for email in cc_list]) if cc_list else "No CC recipients"
        
        preview = (
            f"📧 **EMAIL PREVIEW** 📧\n\n"
            f"**To:** {receiver}\n"
            f"**CC:** {cc_text}\n"
            f"**Subject:** {subject}\n\n"
            f"**Message:**\n"
            f"─────────────────\n"
            f"{body}\n"
            f"─────────────────"
        )
        
        await update.message.reply_text(
            text=preview,
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )
        context.user_data['waiting_for'] = None
    
    # If editing body
    elif context.user_data.get('waiting_for') == 'edit_body_text':
        context.user_data['email_body'] = user_message
        await update.message.reply_text(
            f"✅ Message body updated!"
        )
        
        keyboard = [
            [InlineKeyboardButton("✏️ Edit", callback_data='preview_edit')],
            [InlineKeyboardButton("📧 Send", callback_data='send_email_confirm')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        receiver = context.user_data.get('receiver_email', 'Not set')
        cc_list = context.user_data.get('cc_recipients', [])
        subject = context.user_data.get('email_subject', 'No subject')
        body = context.user_data.get('email_body', 'No body')
        
        cc_text = '\n'.join([f"• {email}" for email in cc_list]) if cc_list else "No CC recipients"
        
        preview = (
            f"📧 **EMAIL PREVIEW** 📧\n\n"
            f"**To:** {receiver}\n"
            f"**CC:** {cc_text}\n"
            f"**Subject:** {subject}\n\n"
            f"**Message:**\n"
            f"─────────────────\n"
            f"{body}\n"
            f"─────────────────"
        )
        
        await update.message.reply_text(
            text=preview,
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )
        context.user_data['waiting_for'] = None

async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle button clicks."""
    query = update.callback_query
    await query.answer()
    
    # Initialize data if needed
    if 'email_flow' not in context.user_data:
        context.user_data['email_flow'] = 'start'
    
    if query.data == 'send_email':
        keyboard = [
            [InlineKeyboardButton("👥 Select Group", callback_data='select_group')],
            [InlineKeyboardButton("✏️ Manual Entry", callback_data='manual_entry')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(
            text="📧 Choose how to select recipients:",
            reply_markup=reply_markup
        )
    
    elif query.data == 'help':
        help_text = (
            "📧 **Email Bot Help**\n\n"
            "1. Click 'Send Email' to start\n"
            "2. Select a group OR enter receiver email manually\n"
            "3. Add additional CC recipients (optional)\n"
            "4. Choose message type (preset or custom)\n"
            "5. Preview and confirm\n"
            "6. Message will be sent!\n\n"
            "/start - Return to main menu"
        )
        await query.edit_message_text(
            text=help_text,
            parse_mode='Markdown'
        )
    
    elif query.data == 'select_group':
        await show_groups(query, context)
    
    elif query.data == 'manual_entry':
        await query.edit_message_text(
            text="📧 Enter the receiver's email address:"
        )
        context.user_data['waiting_for'] = 'receiver_email'
    
    elif query.data.startswith('group_'):
        group_key = query.data.replace('group_', '')
        if group_key in RECEIVER_GROUPS:
            group = RECEIVER_GROUPS[group_key]
            context.user_data['receiver_email'] = group['receiver']
            context.user_data['cc_recipients'] = group['cc'].copy()
            context.user_data['selected_group'] = group_key
            
            # Show group confirmation
            cc_list = '\n'.join([f"• {email}" for email in group['cc']])
            
            keyboard = [
                [InlineKeyboardButton("✏️ Modify CCs", callback_data='modify_cc')],
                [InlineKeyboardButton("✅ Continue", callback_data='done_with_cc')]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await query.edit_message_text(
                text=f"✅ **Group Selected: {group['name']}**\n\n"
                     f"**Main Receiver:** {group['receiver']}\n\n"
                     f"**CC Recipients:**\n{cc_list}",
                reply_markup=reply_markup
            )
    
    elif query.data == 'modify_cc':
        keyboard = [
            [InlineKeyboardButton("➕ Add More CC", callback_data='add_more_cc')],
            [InlineKeyboardButton("🗑️ Remove Last", callback_data='remove_last_cc')],
            [InlineKeyboardButton("✅ Done Modifying", callback_data='done_with_cc')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        cc_list = '\n'.join([f"• {email}" for email in context.user_data.get('cc_recipients', [])])
        cc_text = cc_list if cc_list else "No CC recipients"
        
        await query.edit_message_text(
            text=f"📋 Current CCs:\n{cc_text}\n\nWhat would you like to do?",
            reply_markup=reply_markup
        )
    
    elif query.data == 'add_cc':
        await query.edit_message_text(
            text="📧 Enter CC email address:"
        )
        context.user_data['waiting_for'] = 'cc_email'
    
    elif query.data == 'skip_cc':
        # Skip CC and go to message selection
        await show_message_options(query, context)
    
    elif query.data == 'add_more_cc':
        await query.edit_message_text(
            text="📧 Enter another CC email address:"
        )
        context.user_data['waiting_for'] = 'cc_email'
    
    elif query.data == 'remove_last_cc':
        if context.user_data.get('cc_recipients'):
            removed = context.user_data['cc_recipients'].pop()
            cc_list = '\n'.join([f"• {email}" for email in context.user_data['cc_recipients']])
            
            if context.user_data['cc_recipients']:
                keyboard = [
                    [InlineKeyboardButton("➕ Add More CC", callback_data='add_more_cc')],
                    [InlineKeyboardButton("🗑️ Remove Last", callback_data='remove_last_cc')],
                    [InlineKeyboardButton("✅ Done with CC", callback_data='done_with_cc')]
                ]
                reply_markup = InlineKeyboardMarkup(keyboard)
                await query.edit_message_text(
                    text=f"🗑️ Removed: {removed}\n\nCurrent CC List:\n{cc_list}",
                    reply_markup=reply_markup
                )
            else:
                keyboard = [
                    [InlineKeyboardButton("➕ Add CC", callback_data='add_cc')],
                    [InlineKeyboardButton("✅ Done with CC", callback_data='done_with_cc')]
                ]
                reply_markup = InlineKeyboardMarkup(keyboard)
                await query.edit_message_text(
                    text=f"🗑️ Removed: {removed}\n\nNo CC recipients. Add more?",
                    reply_markup=reply_markup
                )
    
    elif query.data == 'done_with_cc':
        await show_message_options(query, context)
    
    elif query.data == 'use_preset':
        await show_preset_options(query, context)
    
    elif query.data.startswith('preset_'):
        preset_key = query.data.replace('preset_', '')
        if preset_key in PRESET_MESSAGES:
            # Store the selected preset
            context.user_data['selected_preset'] = preset_key
            
            # Check if this preset requires dates (leave/WFH related)
            date_requiring_presets = ['leave_request', 'wfh', 'half_day', 'half_day_leave_wfh']
            
            if preset_key in date_requiring_presets:
                # Ask for date selection instead of directly showing preview
                await show_date_selection(query, context, preset_key)
            else:
                # Non-date presets can go directly to preview
                preset = PRESET_MESSAGES[preset_key]
                context.user_data['email_subject'] = preset['subject']
                context.user_data['email_body'] = preset['body']
                await preview_email(query, context)
    
    elif query.data == 'use_custom':
        await query.edit_message_text(
            text="📝 Enter the email subject:"
        )
        context.user_data['waiting_for'] = 'custom_subject'
    
    elif query.data == 'date_select_range':
        await query.edit_message_text(
            text="📅 Enter start date (format: YYYY-MM-DD or DD/MM/YYYY):\nExample: 2026-02-15"
        )
        context.user_data['waiting_for'] = 'date_range_start'
    
    elif query.data == 'date_select_single':
        await query.edit_message_text(
            text="📅 Enter the date (format: YYYY-MM-DD or DD/MM/YYYY):\nExample: 2026-02-15"
        )
        context.user_data['waiting_for'] = 'date_single'
    
    elif query.data == 'reason_personal':
        context.user_data['leave_reason'] = 'personal reasons'
        await process_date_preset_with_reason(update.callback_query.message, context)
    
    elif query.data == 'reason_custom':
        await query.edit_message_text(
            text="✍️ Enter your reason for leave:"
        )
        context.user_data['waiting_for'] = 'leave_reason'
    
    elif query.data == 'reason_skip':
        context.user_data['leave_reason'] = ''
        await process_date_preset_with_reason(query.message, context)
    
    elif query.data == 'preview_edit':
        keyboard = [
            [InlineKeyboardButton("✏️ Edit Subject", callback_data='edit_subject')],
            [InlineKeyboardButton("✏️ Edit Body", callback_data='edit_body')],
            [InlineKeyboardButton("📧 Send Email", callback_data='send_email_confirm')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(
            text="What would you like to edit?",
            reply_markup=reply_markup
        )
    
    elif query.data == 'edit_subject':
        current_subject = context.user_data.get('email_subject', 'No subject')
        await query.edit_message_text(
            text=f"✏️ **Current Subject:**\n{current_subject}\n\n📝 Enter new subject:",
            parse_mode='Markdown'
        )
        context.user_data['waiting_for'] = 'edit_subject_text'
    
    elif query.data == 'edit_body':
        current_body = context.user_data.get('email_body', 'No body')
        await query.edit_message_text(
            text=f"✏️ **Current Body:**\n─────────────────\n{current_body}\n─────────────────\n\n📝 Enter new message body:",
            parse_mode='Markdown'
        )
        context.user_data['waiting_for'] = 'edit_body_text'
    
    elif query.data == 'send_email_confirm':
        await send_email(query, context)
    
    elif query.data == 'send_another':
        keyboard = [
            [InlineKeyboardButton("📧 Send Another Email", callback_data='send_email')],
            [InlineKeyboardButton("🏠 Back to Home", callback_data='back_to_home')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(
            text="✅ Email sent successfully!\n\nWhat would you like to do?",
            reply_markup=reply_markup
        )
    
    elif query.data == 'back_to_home':
        keyboard = [
            [InlineKeyboardButton("📧 Send Email", callback_data='send_email')],
            [InlineKeyboardButton("❓ Help", callback_data='help')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(
            text="Welcome to Email Bot! 📧\n\nChoose an option below:",
            reply_markup=reply_markup
        )
        context.user_data.clear()

async def show_message_options(query_or_update, context: ContextTypes.DEFAULT_TYPE):
    """Show message type options."""
    keyboard = [
        [InlineKeyboardButton("📌 Use Preset Message", callback_data='use_preset')],
        [InlineKeyboardButton("✍️ Write Custom Message", callback_data='use_custom')]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    if hasattr(query_or_update, 'edit_message_text'):
        await query_or_update.edit_message_text(
            text="📝 Choose message type:",
            reply_markup=reply_markup
        )
    else:
        await query_or_update.reply_text(
            text="📝 Choose message type:",
            reply_markup=reply_markup
        )

async def show_groups(query, context: ContextTypes.DEFAULT_TYPE):
    """Show available receiver groups."""
    keyboard = []
    for key, group in RECEIVER_GROUPS.items():
        button_text = f"{group['name']}"
        keyboard.append([InlineKeyboardButton(button_text, callback_data=f'group_{key}')])
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.edit_message_text(
        text="👥 **Select a receiver group:**",
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )

async def show_date_selection(query, context: ContextTypes.DEFAULT_TYPE, preset_key: str):
    """Show date selection options based on preset type."""
    if preset_key in ['leave_request', 'wfh']:
        # Multi-day leaves/WFH
        keyboard = [
            [InlineKeyboardButton("📅 Select Date Range", callback_data='date_select_range')],
            [InlineKeyboardButton("📅 Single Day", callback_data='date_select_single')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(
            text="📅 **Select date(s) for your leave/WFH:**",
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )
    elif preset_key in ['half_day', 'half_day_leave_wfh']:
        # Single day (half-day)
        keyboard = [
            [InlineKeyboardButton("📅 Select Date", callback_data='date_select_single')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(
            text="📅 **Select the date for your half-day/WFH:**",
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )

async def ask_for_reason(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Ask user to select or enter a reason for leave/WFH."""
    keyboard = [
        [InlineKeyboardButton("📝 Personal Reasons", callback_data='reason_personal')],
        [InlineKeyboardButton("✍️ Custom Reason", callback_data='reason_custom')],
        [InlineKeyboardButton("⏭️ Skip Reason", callback_data='reason_skip')]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        text="📋 **Add a reason (optional):**\n\nChoose 'Personal Reasons', enter a custom reason, or skip.",
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )

async def process_date_preset(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Process the selected preset with dates and show preview."""
    preset_key = context.user_data.get('selected_preset')
    preset = PRESET_MESSAGES.get(preset_key)
    
    if not preset:
        await update.message.reply_text("❌ Error: Preset not found")
        return
    
    # Get dates
    date_start = context.user_data.get('date_start', '')
    date_end = context.user_data.get('date_end', '')
    date_single = context.user_data.get('date_single', '')
    
    # Fill in the dates in the preset body
    body = preset['body']
    
    if preset_key in ['leave_request', 'wfh']:
        if date_end:
            # Date range was selected
            date_range = f"{date_start} to {date_end}"
            body = body.replace('[dates]', date_range)
        else:
            # Single day was selected
            body = body.replace('[dates]', date_single)
    elif preset_key in ['half_day', 'half_day_leave_wfh']:
        # Single day
        body = body.replace('[date]', date_single)
    
    context.user_data['email_subject'] = preset['subject']
    context.user_data['email_body'] = body
    
    # Show preview
    keyboard = [
        [InlineKeyboardButton("✏️ Edit", callback_data='preview_edit')],
        [InlineKeyboardButton("📧 Send", callback_data='send_email_confirm')]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    receiver = context.user_data.get('receiver_email', 'Not set')
    cc_list = context.user_data.get('cc_recipients', [])
    subject = context.user_data.get('email_subject', 'No subject')
    
    cc_text = '\n'.join([f"• {email}" for email in cc_list]) if cc_list else "No CC recipients"
    
    preview = (
        f"📧 **EMAIL PREVIEW** 📧\n\n"
        f"**To:** {receiver}\n"
        f"**CC:** {cc_text}\n"
        f"**Subject:** {subject}\n\n"
        f"**Message:**\n"
        f"─────────────────\n"
        f"{body}\n"
        f"─────────────────"
    )
    
    await update.message.reply_text(
        text=preview,
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )

async def process_date_preset_with_reason(update_or_message, context: ContextTypes.DEFAULT_TYPE):
    """Process preset with dates and optional reason, then show preview."""
    preset_key = context.user_data.get('selected_preset')
    preset = PRESET_MESSAGES.get(preset_key)
    
    if not preset:
        if hasattr(update_or_message, 'reply_text'):
            await update_or_message.reply_text("❌ Error: Preset not found")
        return
    
    # Get dates and reason
    date_start = context.user_data.get('date_start', '')
    date_end = context.user_data.get('date_end', '')
    date_single = context.user_data.get('date_single', '')
    reason = context.user_data.get('leave_reason', '')
    
    # Fill in the dates and reason in the preset body
    body = preset['body']
    
    # Replace dates
    if preset_key in ['leave_request', 'wfh']:
        if date_end:
            # Date range was selected
            date_range = f"{date_start} to {date_end}"
            body = body.replace('[dates]', date_range)
        else:
            # Single day was selected
            body = body.replace('[dates]', date_single)
    elif preset_key in ['half_day', 'half_day_leave_wfh']:
        # Single day
        body = body.replace('[date]', date_single)
    
    # Replace reason - if empty, remove the reason placeholder
    if reason:
        body = body.replace('[reason]', reason)
    else:
        # Remove " [reason]" when no reason is provided
        body = body.replace(' [reason]', '')
    
    context.user_data['email_subject'] = preset['subject']
    context.user_data['email_body'] = body
    
    # Show preview
    keyboard = [
        [InlineKeyboardButton("✏️ Edit", callback_data='preview_edit')],
        [InlineKeyboardButton("📧 Send", callback_data='send_email_confirm')]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    receiver = context.user_data.get('receiver_email', 'Not set')
    cc_list = context.user_data.get('cc_recipients', [])
    subject = context.user_data.get('email_subject', 'No subject')
    
    cc_text = '\n'.join([f"• {email}" for email in cc_list]) if cc_list else "No CC recipients"
    
    preview = (
        f"📧 **EMAIL PREVIEW** 📧\n\n"
        f"**To:** {receiver}\n"
        f"**CC:** {cc_text}\n"
        f"**Subject:** {subject}\n\n"
        f"**Message:**\n"
        f"─────────────────\n"
        f"{body}\n"
        f"─────────────────"
    )
    
    if hasattr(update_or_message, 'reply_text'):
        await update_or_message.reply_text(
            text=preview,
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )

async def show_preset_options(query, context: ContextTypes.DEFAULT_TYPE):
    """Show available preset messages."""
    keyboard = []
    for key, msg in PRESET_MESSAGES.items():
        button_text = f"{msg['subject']}"
        keyboard.append([InlineKeyboardButton(button_text, callback_data=f'preset_{key}')])
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.edit_message_text(
        text="📌 Select a preset message:",
        reply_markup=reply_markup
    )

async def preview_email(query_or_update, context: ContextTypes.DEFAULT_TYPE):
    """Preview the email before sending."""
    receiver = context.user_data.get('receiver_email', 'Not set')
    cc_list = context.user_data.get('cc_recipients', [])
    subject = context.user_data.get('email_subject', 'No subject')
    body = context.user_data.get('email_body', 'No body')
    
    cc_text = '\n'.join([f"• {email}" for email in cc_list]) if cc_list else "No CC recipients"
    
    preview = (
        f"📧 **EMAIL PREVIEW** 📧\n\n"
        f"**To:** {receiver}\n"
        f"**CC:** {cc_text}\n"
        f"**Subject:** {subject}\n\n"
        f"**Message:**\n"
        f"─────────────────\n"
        f"{body}\n"
        f"─────────────────"
    )
    
    keyboard = [
        [InlineKeyboardButton("✏️ Edit", callback_data='preview_edit')],
        [InlineKeyboardButton("📧 Send", callback_data='send_email_confirm')]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    if hasattr(query_or_update, 'edit_message_text'):
        await query_or_update.edit_message_text(
            text=preview,
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )
    else:
        await query_or_update.reply_text(
            text=preview,
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )

async def send_email(query, context: ContextTypes.DEFAULT_TYPE):
    """Send the email using SMTP."""
    try:
        receiver = context.user_data.get('receiver_email')
        cc_list = context.user_data.get('cc_recipients', [])
        subject = context.user_data.get('email_subject')
        body = context.user_data.get('email_body')
        
        # Create email message
        msg = MIMEMultipart()
        msg['From'] = EMAIL_ADDRESS
        msg['To'] = receiver
        if cc_list:
            msg['Cc'] = ', '.join(cc_list)
        msg['Subject'] = subject
        
        msg.attach(MIMEText(body, 'plain'))
        
        # Send email
        with smtplib.SMTP('smtp.gmail.com', 587) as server:
            server.starttls()
            server.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
            
            recipients = [receiver] + cc_list
            server.sendmail(EMAIL_ADDRESS, recipients, msg.as_string())
        
        keyboard = [
            [InlineKeyboardButton("📧 Send Another", callback_data='send_another')],
            [InlineKeyboardButton("🏠 Home", callback_data='back_to_home')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(
            text="✅ **Email sent successfully!** 📧\n\nWhat's next?",
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )
        
    except Exception as e:
        await query.edit_message_text(
            text=f"❌ Error sending email: {str(e)}\n\nPlease check your email credentials in .env file"
        )

def main():
    """Start the bot."""
    if not BOT_TOKEN:
        print("Error: TELEGRAM_BOT_TOKEN not found in environment variables!")
        return
    
    if not EMAIL_ADDRESS or not EMAIL_PASSWORD:
        print("Error: EMAIL_ADDRESS or EMAIL_PASSWORD not found in environment variables!")
        return
    
    # Create the Application
    application = Application.builder().token(BOT_TOKEN).build()
    
    # Register handlers
    application.add_handler(CommandHandler("start", start))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    application.add_handler(CallbackQueryHandler(button_callback))
    
    # Start the bot
    print("✅ Email Bot is starting...")
    print(f"📧 Email account: {EMAIL_ADDRESS}")
    print(f"👥 Receiver groups: {list(RECEIVER_GROUPS.keys())}")
    print("⏳ Bot is running and waiting for messages...\n")
    
    try:
        application.run_polling(allowed_updates=Update.ALL_TYPES)
    except KeyboardInterrupt:
        print("\n⏸️ Bot stopped by user")
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == '__main__':
    main()

