# bot.py
import os
import sys
import telebot
import random
from telebot import types

import config
import database

# ۱. دریافت توکن از متغیرهای محیطی
TOKEN = os.environ.get("BOT_TOKEN")
if not TOKEN:
    print("خطای حیاتی: متغیر BOT_TOKEN تنظیم نشده است!")
    sys.exit(1)

# روشن کردن ربات
bot = telebot.TeleBot(TOKEN)

# یک دیکشنری موقت در حافظه رم برای نگهداری وضعیت کاربر 
# (مثلاً وقتی اسمش را می‌پرسیم، باید یادمان بماند که در مرحله بعدی سن او را بپرسیم)
user_session_state = {}

# ==========================================
# بخش منوها و دکمه‌ها
# ==========================================

def get_main_menu():
    """ساخت دکمه‌های اصلی پایین صفحه (کیبورد معمولی)"""
    # resize_keyboard=True باعث می‌شود دکمه‌ها نصف صفحه را اشغال نکنند و جمع‌وجور شوند
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    btn_log = types.KeyboardButton("📝 ثبت فعالیت امروز")
    btn_stats = types.KeyboardButton("📊 کارنامه من")
    markup.row(btn_log, btn_stats)
    return markup

def get_activity_inline_menu():
    """ساخت دکمه‌های شیشه‌ای (زیر پیام) برای انتخاب نوع فعالیت"""
    markup = types.InlineKeyboardMarkup(row_width=2)
    # callback_data همان پیام مخفی است که وقتی کاربر روی دکمه کلیک می‌کند، به سرور ما ارسال می‌شود
    buttons = [
        types.InlineKeyboardButton("📚 مطالعه (ساعت)", callback_data="act_Study"),
        types.InlineKeyboardButton("💼 کار (ساعت)", callback_data="act_Work"),
        types.InlineKeyboardButton("🏋️‍♂️ ورزش (دقیقه)", callback_data="act_Exercise"),
        types.InlineKeyboardButton("📖 کتاب (صفحه)", callback_data="act_Reading"),
        types.InlineKeyboardButton("🧠 یادگیری (ساعت)", callback_data="act_Learning"),
        types.InlineKeyboardButton("💻 پروژه شخصی (ساعت)", callback_data="act_Project"),
    ]
    markup.add(*buttons)
    
    # دکمه پایان را در یک ردیف جداگانه و بزرگتر پایین بقیه قرار می‌دهیم
    btn_done = types.InlineKeyboardButton("🛑 پایان و محاسبه امتیاز", callback_data="act_Done")
    markup.add(btn_done)
    
    return markup

# ==========================================
# بخش ثبت‌نام و نقطه شروع (دستور /start)
# ==========================================

@bot.message_handler(commands=['start'])
def start_command(message):
    user_id = message.from_user.id
    # چک می‌کنیم آیا این کاربر قبلاً در دیتابیس ما ثبت شده یا نه
    user = database.get_user(user_id)
    
    if user:
        # اگر کاربر وجود داشت، نام او (user[0]) را از دیتابیس می‌گیریم
        bot.send_message(
            message.chat.id, 
            f"خوش برگشتی {user[0]}. آماده‌ای تا شکست‌های باشکوهت رو ثبت کنی یا واقعاً امروز کار مفیدی کردی؟",
            reply_markup=get_main_menu()
        )
    else:
        # اگر کاربر جدید بود، فرآیند ثبت‌نام را شروع می‌کنیم
        msg = bot.send_message(
            message.chat.id, 
            "به ربات «سرکوفت» خوش اومدی. تنها رباتی که اونقدر دوستت داره که حاضر بهت بگه داری زندگیت رو هدر میدی!\n\nاسمت چیه؟"
        )
        # این دستور جادویی به تلگرام می‌گوید: "پیام بعدی این کاربر را بفرست به تابع process_name_step"
        bot.register_next_step_handler(msg, process_name_step)

def process_name_step(message):
    # اگر کاربر دستور /start را فرستاد، چرخه را می‌شکنیم و او را به تابع استارت می‌فرستیم
    if message.text == '/start':
        bot.clear_step_handler_by_chat_id(message.chat.id) # پاک کردن حافظه مسیر
        start_command(message)
        return

    name = message.text.strip()
    
    if not name:
        msg = bot.send_message(message.chat.id, "خجالت نکش. اسمت رو به من بگو.")
        bot.register_next_step_handler(msg, process_name_step)
        return
    
    user_session_state[message.from_user.id] = {"name": name}
    
    msg = bot.send_message(message.chat.id, f"از آشناییت خوشوقتم {name}. چند سالته؟ (فقط عدد بفرست)")
    bot.register_next_step_handler(msg, process_age_step)

def process_age_step(message):
    # خروج اضطراری برای مرحله سن
    if message.text == '/start':
        bot.clear_step_handler_by_chat_id(message.chat.id)
        start_command(message)
        return

    user_id = message.from_user.id
    try:
        age = int(message.text.strip())
        name = user_session_state[user_id]["name"]
        
        database.register_user(user_id, name, age)
        del user_session_state[user_id]
        
        bot.send_message(
            message.chat.id, 
            f"پروفایلت کامل شد! {age} سالته و هنوز برای انجام کارهات به سرکوفت‌های یه ربات تلگرامی نیاز داری. بیا شروع کنیم.",
            reply_markup=get_main_menu()
        )
    except (ValueError, KeyError):
        msg = bot.send_message(message.chat.id, "لطفاً برای سنِت فقط یک عدد انگلیسی بفرست (مثلاً 24):")
        bot.register_next_step_handler(msg, process_age_step)
        


# ==========================================
# بخش ثبت فعالیت‌ها (دکمه‌های منوی اصلی)
# ==========================================

@bot.message_handler(func=lambda msg: msg.text == "📝 ثبت فعالیت امروز")
def show_logging_interface(message):
    bot.send_message(
        message.chat.id, 
        "کدوم یکی از این کارها رو امروز انجام دادی؟ (اگه اصلاً کاری کردی البته):", 
        reply_markup=get_activity_inline_menu()
    )

@bot.message_handler(func=lambda msg: msg.text == "📊 کارنامه من")
def show_statistics(message):
    user_id = message.from_user.id
    logs = database.get_daily_logs(user_id)
    
    if not logs:
        bot.send_message(message.chat.id, "کارنامه‌ت امروز کاملاً خالیه. واقعاً شوکه‌کننده است.")
        return
        
    report = "📆 **خلاصه فعالیت‌های امروز تو:**\n\n"
    for activity, qty in logs:
        report += f"🔹 {activity}: {qty}\n"
        
    bot.send_message(message.chat.id, report, parse_mode="Markdown")

# ==========================================
# بخش مدیریت دکمه‌های شیشه‌ای و محاسبه امتیاز
# ==========================================

@bot.callback_query_handler(func=lambda call: call.data.startswith('act_'))
def handle_activity_selection(call):
    # 🌟 تغییر جدید ۱: ارسال تاییدیه به تلگرام برای حذف آیکون لودینگ از روی دکمه
    bot.answer_callback_query(call.id)
    
    user_id = call.from_user.id
    action = call.data.split('_')[1] 
    
    if action == "Done":
        process_daily_score(call)
        return

    user_session_state[user_id] = {"current_activity": action}
    
    bot.edit_message_text(
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        text=f"چقدر برای **{action}** زمان گذاشتی یا انجامش دادی؟ (فقط عدد بفرست):",
        parse_mode="Markdown"
    )
    bot.register_next_step_handler(call.message, process_activity_metric)

def process_activity_metric(message):
    # خروج اضطراری (مثل مرحله قبل)
    if message.text == '/start':
        bot.clear_step_handler_by_chat_id(message.chat.id)
        start_command(message)
        return

    user_id = message.from_user.id
    try:
        # تبدیل متن به عدد اعشاری (float) تا کاربر بتواند مثلاً 1.5 ساعت هم وارد کند
        quantity = float(message.text.strip())
        state = user_session_state.get(user_id)
        
        if state and "current_activity" in state:
            activity = state["current_activity"]
            
            # ثبت در دیتابیس
            database.log_activity(user_id, activity, quantity)
            del user_session_state[user_id]
            
            bot.send_message(
                message.chat.id, 
                f"✅ مقدار {quantity} برای {activity} ثبت شد.", 
                reply_markup=get_main_menu()
            )
            # منوی شیشه‌ای را دوباره می‌فرستیم تا اگر خواست کار دیگری را هم ثبت کند
            bot.send_message(
                message.chat.id, 
                "چیز دیگه‌ای هم هست که بخوای اضافه کنی؟", 
                reply_markup=get_activity_inline_menu()
            )
        else:
            bot.send_message(message.chat.id, "خطا در حافظه موقت. لطفاً دوباره تلاش کن.", reply_markup=get_main_menu())
            
    except ValueError:
        msg = bot.send_message(message.chat.id, "لطفاً فقط یک عدد انگلیسی بفرست (مثلاً 2 یا 1.5):")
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
        
    if total_score <= config.SCORE_THRESHOLDS["LOW_MAX"]:
        tier = "LOW"
    elif total_score <= config.SCORE_THRESHOLDS["MEDIUM_MAX"]:
        tier = "MEDIUM"
    else:
        tier = "HIGH"
        
    roast_template = random.choice(config.ROASTS[tier])
    final_roast = roast_template.replace("{name}", user_name)
    
    # 🌟 تغییر جدید ۲: اضافه کردن reply_markup=None برای حذف دکمه‌های شیشه‌ای پس از اتمام
    bot.edit_message_text(
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        text=f"📊 **محاسبه امتیاز روزانه انجام شد**\nمجموع امتیاز تو: {total_score:.1f}\n\n_{final_roast}_",
        parse_mode="Markdown",
        reply_markup=None 
    )

# ==========================================
# روشن کردن و اجرای دائمی ربات
# ==========================================

if __name__ == "__main__":
    print("Connecting to PostgreSQL Database...")
    database.init_db()
    print("Database Initialized successfully.")
    print("Bot is up and listening for inputs...")
    
    # این دستور باعث می‌شود ربات خاموش نشود و همیشه منتظر پیام بماند
    bot.infinity_polling()