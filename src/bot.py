# bot.py
import os
import sys
import random
import telebot
from telebot import types

import config
import database

# 1. Get the token from environmental variables
TOKEN = os.environ.get("BOT_TOKEN")
if not TOKEN:
    print("Critical error: BOT_TOKEN variable not set!")
    sys.exit(1)

# Initialize the bot
bot = telebot.TeleBot(TOKEN)

# Temporary dictionary to manage user state in RAM
user_session_state = {}

# Dictionary to store the used roasts for each user during the day (to prevent repetition)
user_used_roasts = {}

# ==========================================

# Dictionary for translating activity names and defining their units in messages
ACTIVITY_TRANSLATIONS = {
    "Study": {"fa": "مطالعه", "unit": "ساعت"},
    "Work": {"fa": "کار", "unit": "ساعت"},
    "Exercise": {"fa": "ورزش", "unit": "دقیقه"},
    "Reading": {"fa": "کتاب", "unit": "صفحه"},
    "Learning": {"fa": "یادگیری", "unit": "ساعت"},
    "Project": {"fa": "پروژه شخصی", "unit": "ساعت"}
}

def normalize_persian_numbers(text):
    """Converts Persian and Arabic numbers to English and fixes decimal points"""
    persian_digits = '۰۱۲۳۴۵۶۷۸۹'
    arabic_digits = '٠١٢٣٤٥٦٧٨٩'
    english_digits = '0123456789'
    
    # Create a translation table for converting characters
    translation_table = str.maketrans(persian_digits + arabic_digits, english_digits + english_digits)
    
    # Convert numbers
    english_text = text.translate(translation_table)
    
    # Convert various types of decimal commas and slashes to a standard decimal dot
    english_text = english_text.replace('٫', '.').replace('/', '.')
    
    return english_text

# ==========================================
# Menus and buttons section
# ==========================================

def get_main_menu():
    """Creates the main buttons at the bottom of the screen (regular keyboard)"""
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    btn_log = types.KeyboardButton("ثبت فعالیت امروز 📝")
    btn_stats = types.KeyboardButton("کارنامه من 📊")
    markup.row(btn_log, btn_stats)
    return markup

def get_activity_inline_menu():
    """Creates inline buttons along with dedicated finish and exit buttons"""
    markup = types.InlineKeyboardMarkup(row_width=2)
    buttons = [
        types.InlineKeyboardButton("مطالعه (ساعت) 📚", callback_data="act_Study"),
        types.InlineKeyboardButton("کار (ساعت) 💼", callback_data="act_Work"),
        types.InlineKeyboardButton("ورزش (دقیقه) 🏋️‍♂️", callback_data="act_Exercise"),
        types.InlineKeyboardButton("کتاب (صفحه) 📖", callback_data="act_Reading"),
        types.InlineKeyboardButton("یادگیری (ساعت) 🧠", callback_data="act_Learning"),
        types.InlineKeyboardButton("پروژه شخصی (ساعت) 💻", callback_data="act_Project"),
    ]
    markup.add(*buttons)
    
    # Main navigation buttons
    markup.row(types.InlineKeyboardButton("پایان و محاسبه امتیاز 🛑", callback_data="act_Done"))
    markup.row(types.InlineKeyboardButton("خروج ❌", callback_data="act_Exit"))
    
    return markup

def get_cancel_menu():
    """Creates a large bottom button to cancel and return to the activities menu"""
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
    markup.add(types.KeyboardButton("لغو فرآیند ❌"))
    return markup

def get_admin_menu():
    """Creates the admin panel keyboard"""
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    btn_stats = types.KeyboardButton("آمار کلی ربات 📈")
    btn_broadcast = types.KeyboardButton("ارسال پیام همگانی 📣")
    btn_back = types.KeyboardButton("بازگشت به منوی کاربر 🔙")
    markup.row(btn_stats, btn_broadcast)
    markup.row(btn_back)
    return markup

# ==========================================
# Registration and /start command section
# ==========================================
# @bot.message_handler(commands=['start'])
# def start_command(message):
#     user_id = message.from_user.id
#     user = database.get_user(user_id)
    
#     if user:
#         bot.send_message(
#             message.chat.id, 
#             f"خوش برگشتی {user[0]}. آماده‌ای تا شکست‌های باشکوهت رو ثبت کنی یا واقعاً امروز کار مفیدی کردی؟",
#             reply_markup=get_main_menu()
#         )
#     else:
#         msg = bot.send_message(
#             message.chat.id, 
#             "به ربات «سرکوفت» خوش اومدی. تنها رباتی که اونقدر دوستت داره که حاضر بهت بگه داری زندگیت رو هدر میدی!\n\nاسمت چیه؟"
#         )
#         bot.register_next_step_handler(msg, process_name_step)
@bot.message_handler(commands=['start'])
def start_command(message):
    user_id = message.from_user.id
    user = database.get_user(user_id)
    
    if user:
        bot.send_message(
            message.chat.id, 
            f"خوش برگشتی {user[0]}. آماده‌ای تا شکست‌های باشکوهت رو ثبت کنی یا واقعاً امروز کار مفیدی کردی؟",
            reply_markup=get_main_menu()
        )
    else:
        # 🌟 New and complete welcome message text
        welcome_text = (
            "🎯 **به ربات «سرکوفت» خوش اومدی!**\n\n"
            "در ظاهر، من یک Habit Tracker (ردیاب عادت) هستم که فعالیت‌های روزانه‌ت رو با دقت ثبت و تحلیل می‌کنم. "
            "اما در باطن، من اینجام تا بر اساس عملکردت بهت **سرکوفت** بزنم!\n\n"
            "📈 **قوانین بازی:**\n"
            "هرچی در طول روز کارهای مفیدتری انجام بدی و امتیاز بالاتری بگیری، شدت سرکوفتی که می‌خوری کمتر می‌شه.\n\n"
            "⚠️ **نکته طلایی:**\n"
            "فکر نکن اگه عالی باشی تشویقت می‌کنم! اینجا حتی با بهترین عملکرد هم باز یه سرکوفتِ ریز و مجلسی نوش جان می‌کنی. \n\n"
            "خب، برای شروع این رابطه سمی، اول تعارف رو بذار کنار و **اسمت** رو بگو:"
        )
        msg = bot.send_message(
            message.chat.id, 
            welcome_text,
            parse_mode="Markdown"
        )
        bot.register_next_step_handler(msg, process_name_step)
        
        
@bot.message_handler(commands=['reset'])
def reset_developer_account(message):
    """Hidden command to clear the developer's test account"""
    user_id = message.from_user.id
    
    conn = database.get_conn()
    cur = conn.cursor()
    # Clear user history from both tables
    cur.execute("DELETE FROM daily_logs WHERE user_id = %s", (user_id,))
    cur.execute("DELETE FROM users WHERE telegram_id = %s", (user_id,))
    conn.commit()
    cur.close()
    conn.close()
    
    bot.send_message(
        message.chat.id, 
        "💥 بوم! تمام اطلاعاتت از دیتابیس پودر شد. حالا دوباره /start رو بفرست تا مثل یک غریبه باهات برخورد کنم.",
        reply_markup=types.ReplyKeyboardRemove() # Also removes the previous keyboard
    )
    

@bot.message_handler(commands=['admin'])
def admin_panel_command(message):
    """Entry point for the admin panel"""
    user_id = message.from_user.id
    
    # Security check: Only allowed admins can pass
    if user_id not in config.ADMINS:
        bot.send_message(message.chat.id, "دسترسی غیرمجاز! شما ادمین نیستید. 🤨")
        return
        
    bot.send_message(
        message.chat.id, 
        "به پنل مدیریت مخفی خوش آمدید ارباب! 👑\nچه دستوری دارید؟", 
        reply_markup=get_admin_menu()
    )

@bot.message_handler(func=lambda msg: msg.text == "بازگشت به منوی کاربر 🔙")
def exit_admin_panel(message):
    """Exits the admin panel and returns to normal user mode"""
    bot.send_message(
        message.chat.id, 
        "پنل مدیریت بسته شد. بازگشت به حالت عادی:", 
        reply_markup=get_main_menu()
    )

@bot.message_handler(func=lambda msg: msg.text == "آمار کلی ربات 📈")
def show_admin_stats(message):
    """Shows global statistics only to admins"""
    if message.from_user.id not in config.ADMINS:
        return
        
    users_count, logs_count = database.get_total_stats()
    text = (
        "📊 **آمار زنده ربات سرکوفت:**\n\n"
        f"👤 تعداد کل قربانیان (کاربران): {users_count} نفر\n"
        f"📝 تعداد کل سرکوفت‌های ثبت شده (فعالیت‌ها): {logs_count} مورد"
    )
    bot.send_message(message.chat.id, text, parse_mode="Markdown")

def process_name_step(message):
    if message.text == '/start':
        bot.clear_step_handler_by_chat_id(message.chat.id)
        start_command(message)
        return

    name = message.text.strip()
    if not name:
        msg = bot.send_message(message.chat.id, "خجالت نکش. اسمت رو به من بگو.")
        bot.register_next_step_handler(msg, process_name_step)
        return
    
    user_session_state[message.from_user.id] = {"name": name}
    msg = bot.send_message(message.chat.id, f"از آشناییت خوشحالم {name}. چند سالته؟ (فقط عدد بفرست)")
    bot.register_next_step_handler(msg, process_age_step)

def process_age_step(message):
    if message.text == '/start':
        bot.clear_step_handler_by_chat_id(message.chat.id)
        start_command(message)
        return

    user_id = message.from_user.id
    try:
        normalized_text = normalize_persian_numbers(message.text.strip())
        age = int(normalized_text)
        name = user_session_state[user_id]["name"]
        
        database.register_user(user_id, name, age)
        del user_session_state[user_id]
        
        bot.send_message(
            message.chat.id, 
            f"پروفایلت کامل شد!\n {age} سالته و هنوز برای انجام کارهات به سرکوفت‌های یه ربات تلگرامی نیاز داری. بیا شروع کنیم.",
            reply_markup=get_main_menu()
        )
    except (ValueError, KeyError):
        msg = bot.send_message(message.chat.id, "لطفاً برای سنِت فقط یک عدد انگلیسی بفرست (مثلاً 24):")
        bot.register_next_step_handler(msg, process_age_step)

# ==========================================
# Activity logging and main buttons section
# ==========================================

@bot.message_handler(func=lambda msg: msg.text == "ثبت فعالیت امروز 📝")
def show_logging_interface(message):
    bot.clear_step_handler_by_chat_id(message.chat.id)
    bot.send_message(
        message.chat.id, 
        "کدوم یکی از این کارها رو امروز انجام دادی؟ (اگه اصلاً کاری کردی البته):", 
        reply_markup=get_activity_inline_menu()
    )

@bot.message_handler(func=lambda msg: msg.text == "کارنامه من 📊")
def show_statistics(message):
    bot.clear_step_handler_by_chat_id(message.chat.id)
    user_id = message.from_user.id
    logs = database.get_daily_logs(user_id)
    
    if not logs:
        bot.send_message(
            message.chat.id, 
            "کارنامه‌ت برای امروز کاملاً خالیه! 🕸\n\nهنوز هیچی ثبت نکردی. اول از منوی پایین دکمه «📝 ثبت فعالیت امروز» رو بزن تا ببینم اصلاً کاری کردی یا نه.",
            reply_markup=get_main_menu()
        )
        return
        
    report = "📆 **خلاصه فعالیت‌های امروز تو:**\n\n"
    for activity, qty in logs:
        # Translate the activity name for display in the report
        act_info = ACTIVITY_TRANSLATIONS.get(activity, {"fa": activity, "unit": ""})
        act_name = act_info["fa"]
        act_unit = act_info["unit"]
        
        report += f"🔹 {act_name}: {qty} {act_unit}\n"
        
    bot.send_message(message.chat.id, report, parse_mode="Markdown")

# ==========================================
# Inline buttons management and processes section
# ==========================================
@bot.callback_query_handler(func=lambda call: call.data.startswith('act_'))
def handle_activity_selection(call):
    bot.answer_callback_query(call.id)
    user_id = call.from_user.id
    action = call.data.split('_')[1] 
    
    # Execute completion logic and calculate score
    if action == "Done":
        process_daily_score(call)
        return

    # Execute dedicated exit logic (user request)
    if action == "Exit":
        # 🌟 New change: Delete the menu upon exit to clean up the chat
        try:
            bot.delete_message(chat_id=call.message.chat.id, message_id=call.message.message_id)
        except Exception:
            pass
            
        bot.send_message(
            call.message.chat.id,
            "جلسه سرکوفت امروز تموم شد! 🛋\nمنوی اصلی دوباره برات فعال شده. فردا بیا ببینم بالاخره می‌خوای آدم بشی یا نه.",
            reply_markup=get_main_menu()
        )
        return

    # Save the current activity in temporary memory
    user_session_state[user_id] = {"current_activity": action}
    
    # 🌟 Fix for issue 2: Instead of hiding buttons, delete the entire previous menu message to declutter the chat
    try:
        bot.delete_message(chat_id=call.message.chat.id, message_id=call.message.message_id)
    except Exception:
        pass
    
    # Extract the Persian name and unit from the dictionary
    act_info = ACTIVITY_TRANSLATIONS.get(action, {"fa": action, "unit": "واحد"})
    act_name = act_info["fa"]
    act_unit = act_info["unit"]
    
    msg = bot.send_message(
        call.message.chat.id,
        f"چقدر برای **«{act_name}»** زمان گذاشتی یا انجامش دادی؟\n(بر اساس **{act_unit}** عدد بفرست یا برای خروج دکمه لغو رو بزن):",
        parse_mode="Markdown",
        reply_markup=get_cancel_menu()
    )
    bot.register_next_step_handler(msg, process_activity_metric)

def process_activity_metric(message):
    if message.text == '/start':
        bot.clear_step_handler_by_chat_id(message.chat.id)
        start_command(message)
        return

    user_id = message.from_user.id

    if message.text in ["❌ لغو فرآیند", "لغو", "انصراف"]:
        bot.clear_step_handler_by_chat_id(message.chat.id)
        if user_id in user_session_state:
            del user_session_state[user_id]
        
        # Return to the inline activities menu
        show_logging_interface(message)
        return

    if message.text in ["ثبت فعالیت امروز 📝", "کارنامه من 📊"]:
        bot.clear_step_handler_by_chat_id(message.chat.id)
        if message.text == "📝 ثبت فعالیت امروز":
            show_logging_interface(message)
        else:
            show_statistics(message)
        return

    try:
        normalized_text = normalize_persian_numbers(message.text.strip())
        quantity = float(normalized_text)
        state = user_session_state.get(user_id)
        
        if state and "current_activity" in state:
            activity = state["current_activity"]
            
            # Extract the name and unit for the messages
            act_info = ACTIVITY_TRANSLATIONS.get(activity, {"fa": activity, "unit": ""})
            act_name = act_info["fa"]
            act_unit = act_info["unit"]
            
            # 🌟 Validation 1: Prevent zero or negative numbers
            if quantity <= 0:
                msg = bot.send_message(
                    message.chat.id, 
                    "مقدار وارد شده باید بیشتر از صفر باشد. لطفاً یک عدد معتبر بفرست:"
                )
                bot.register_next_step_handler(msg, process_activity_metric)
                return
            
            # 🌟 Validation 2: Prevent unrealistic numbers (check the allowed limit from the config file)
            max_allowed = config.ACTIVITY_LIMITS.get(activity, 24.0)
            if quantity > max_allowed:
                msg = bot.send_message(
                    message.chat.id, 
                    f"سقف مجاز ثبت برای «{act_name}» در یک روز {max_allowed} {act_unit} است. لطفاً عدد واقعی‌تری بفرست:"
                )
                bot.register_next_step_handler(msg, process_activity_metric)
                return
            
            database.log_activity(user_id, activity, quantity)
            del user_session_state[user_id]
            
            bot.send_message(
                message.chat.id, 
                f"مقدار {quantity} {act_unit} برای «{act_name}» ثبت شد. ✅"
            )
            
            # Redisplay the activities menu to select the next task
            show_logging_interface(message)
        else:
            bot.send_message(message.chat.id, "خطا در حافظه موقت. لطفاً دوباره تلاش کن.", reply_markup=get_main_menu())
            
    except ValueError:
        msg = bot.send_message(message.chat.id, "لطفاً فقط یک عدد بفرست (مثلاً 2 یا 1.5):")
        bot.register_next_step_handler(msg, process_activity_metric)

def process_daily_score(call):
    user_id = call.from_user.id
    logs = database.get_daily_logs(user_id)
    user_info = database.get_user(user_id)
    user_name = user_info[0] if user_info else "دوست عزیز"
    
    total_score = 0
    for activity, qty in logs:
        weight = config.SCORE_WEIGHTS.get(activity, 0)
        total_score += qty * weight
        
    # FIX: Cap total score at 100.0 instead of blocking users from entering the HIGH tier.
    # Since config.SCORE_THRESHOLDS["MEDIUM_MAX"] is 99.0, capping at 100.0 safely allows 
    # highly productive users to trigger HIGH tier roasts without letting points break UI formatting.
    total_score = min(total_score, 100.0)
        
    if total_score <= config.SCORE_THRESHOLDS["LOW_MAX"]:
        tier = "LOW"
    elif total_score <= config.SCORE_THRESHOLDS["MEDIUM_MAX"]:
        tier = "MEDIUM"
    else:
        tier = "HIGH"
        
    # Filter out duplicate roasts for the user during the day
    if user_id not in user_used_roasts:
        user_used_roasts[user_id] = []
        
    available_roasts = config.ROASTS[tier]
    unseen_roasts = [r for r in available_roasts if r not in user_used_roasts[user_id]]
    
    if not unseen_roasts:
        user_used_roasts[user_id] = [r for r in user_used_roasts[user_id] if r not in available_roasts]
        unseen_roasts = available_roasts
        
    roast_template = random.choice(unseen_roasts)
    user_used_roasts[user_id].append(roast_template)
    
    final_roast = roast_template.replace("{name}", user_name)
    
    exit_markup = types.InlineKeyboardMarkup()
    exit_markup.add(types.InlineKeyboardButton("خروج و بازگشت به منو ❌", callback_data="act_Exit"))
    
    bot.edit_message_text(
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        text=f"📊 **محاسبه امتیاز روزانه انجام شد**\nمجموع امتیاز تو: {total_score:.1f} از 100\n\n_{final_roast}_",
        parse_mode="Markdown",
        reply_markup=exit_markup
    )
# ==========================================
# Run the bot server
# ==========================================

if __name__ == "__main__":
    print("Connecting to PostgreSQL Database...")
    database.init_db()
    print("Database Initialized successfully.")
    print("Bot is up and listening for inputs...")
    bot.infinity_polling()