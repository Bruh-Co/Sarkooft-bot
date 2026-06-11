# bot.py
import os
import sys
import random
import telebot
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

# دیکشنری موقت برای مدیریت وضعیت کاربر در حافظه رم
user_session_state = {}

# دیکشنری برای ذخیره سرکوفت‌های استفاده شده هر کاربر در طول روز (جلوگیری از تکرار)
user_used_roasts = {}

# ==========================================

# دیکشنری برای ترجمه نام فعالیت‌ها و مشخص کردن واحد آن‌ها در پیام‌ها
ACTIVITY_TRANSLATIONS = {
    "Study": {"fa": "مطالعه", "unit": "ساعت"},
    "Work": {"fa": "کار", "unit": "ساعت"},
    "Exercise": {"fa": "ورزش", "unit": "دقیقه"},
    "Reading": {"fa": "کتاب", "unit": "صفحه"},
    "Learning": {"fa": "یادگیری", "unit": "ساعت"},
    "Project": {"fa": "پروژه شخصی", "unit": "ساعت"}
}

def normalize_persian_numbers(text):
    """تبدیل اعداد فارسی و عربی به انگلیسی و اصلاح ممیزها"""
    persian_digits = '۰۱۲۳۴۵۶۷۸۹'
    arabic_digits = '٠١٢٣٤٥٦٧٨٩'
    english_digits = '0123456789'
    
    # ساخت جدول ترجمه برای تبدیل کاراکترها
    translation_table = str.maketrans(persian_digits + arabic_digits, english_digits + english_digits)
    
    # تبدیل اعداد
    english_text = text.translate(translation_table)
    
    # تبدیل انواع ممیزها و اسلش‌ها به نقطه استاندارد اعشاری
    english_text = english_text.replace('٫', '.').replace('/', '.')
    
    return english_text

# ==========================================
# بخش منوها و دکمه‌ها
# ==========================================

def get_main_menu():
    """ساخت دکمه‌های اصلی پایین صفحه (کیبورد معمولی)"""
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    btn_log = types.KeyboardButton("📝 ثبت فعالیت امروز")
    btn_stats = types.KeyboardButton("📊 کارنامه من")
    markup.row(btn_log, btn_stats)
    return markup

def get_activity_inline_menu():
    """ساخت دکمه‌های شیشه‌ای همراه با دکمه پایان و خروج اختصاصی"""
    markup = types.InlineKeyboardMarkup(row_width=2)
    buttons = [
        types.InlineKeyboardButton("📚 مطالعه (ساعت)", callback_data="act_Study"),
        types.InlineKeyboardButton("💼 کار (ساعت)", callback_data="act_Work"),
        types.InlineKeyboardButton("🏋️‍♂️ ورزش (دقیقه)", callback_data="act_Exercise"),
        types.InlineKeyboardButton("📖 کتاب (صفحه)", callback_data="act_Reading"),
        types.InlineKeyboardButton("🧠 یادگیری (ساعت)", callback_data="act_Learning"),
        types.InlineKeyboardButton("💻 پروژه شخصی (ساعت)", callback_data="act_Project"),
    ]
    markup.add(*buttons)
    
    # دکمه‌های ناوبری اصلی
    markup.row(types.InlineKeyboardButton("🛑 پایان و محاسبه امتیاز", callback_data="act_Done"))
    markup.row(types.InlineKeyboardButton("❌ خروج", callback_data="act_Exit"))
    
    return markup

def get_cancel_menu():
    """ساخت دکمه بزرگ پایین صفحه برای انصراف و بازگشت به منوی فعالیت‌ها"""
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
    markup.add(types.KeyboardButton("❌ لغو فرآیند"))
    return markup

# ==========================================
# بخش ثبت‌نام و دستور /start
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
        # 🌟 متن پیام خوش‌آمدگویی جدید و کامل
        welcome_text = (
            "🎯 **به ربات «سرکوفت» خوش اومدی!**\n\n"
            "در ظاهر، من یک Habit Tracker (ردیاب عادت) هستم که فعالیت‌های روزانه‌ت رو با دقت ثبت و تحلیل می‌کنم. "
            "اما در باطن، من اینجام تا بر اساس عملکردت بهت **سرکوفت** بزنم!\n\n"
            "📈 **قوانین بازی:**\n"
            "هرچی در طول روز کارهای مفیدتری انجام بدی و امتیاز بالاتری بگیری، شدت سرکوفتی که می‌خوری کمتر می‌شه.\n\n"
            "⚠️ **نکته طلایی:**\n"
            "فکر نکن اگه عالی باشی تشویقت می‌کنم! اینجا حتی با بهترین عملکرد هم باز یه سرکوفتِ ریز و مجلسی نوش جان می‌کنی. 😏\n\n"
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
    """دستور مخفی برای پاک کردن اکانت تستی برنامه‌نویس"""
    user_id = message.from_user.id
    
    conn = database.get_conn()
    cur = conn.cursor()
    # پاک کردن تاریخچه کاربر از هر دو جدول
    cur.execute("DELETE FROM daily_logs WHERE user_id = %s", (user_id,))
    cur.execute("DELETE FROM users WHERE telegram_id = %s", (user_id,))
    conn.commit()
    cur.close()
    conn.close()
    
    bot.send_message(
        message.chat.id, 
        "💥 بوم! تمام اطلاعاتت از دیتابیس پودر شد. حالا دوباره /start رو بفرست تا مثل یک غریبه باهات برخورد کنم.",
        reply_markup=types.ReplyKeyboardRemove() # کیبورد قبلی رو هم پاک میکنه
    )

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
# بخش ثبت فعالیت‌ها و دکمه‌های اصلی
# ==========================================

@bot.message_handler(func=lambda msg: msg.text == "📝 ثبت فعالیت امروز")
def show_logging_interface(message):
    bot.clear_step_handler_by_chat_id(message.chat.id)
    bot.send_message(
        message.chat.id, 
        "کدوم یکی از این کارها رو امروز انجام دادی؟ (اگه اصلاً کاری کردی البته):", 
        reply_markup=get_activity_inline_menu()
    )

@bot.message_handler(func=lambda msg: msg.text == "📊 کارنامه من")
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
        # ترجمه نام فعالیت برای نمایش در کارنامه
        act_info = ACTIVITY_TRANSLATIONS.get(activity, {"fa": activity, "unit": ""})
        act_name = act_info["fa"]
        act_unit = act_info["unit"]
        
        report += f"🔹 {act_name}: {qty} {act_unit}\n"
        
    bot.send_message(message.chat.id, report, parse_mode="Markdown")

# ==========================================
# بخش مدیریت دکمه‌های شیشه‌ای و فرآیندها
# ==========================================

@bot.callback_query_handler(func=lambda call: call.data.startswith('act_'))
def handle_activity_selection(call):
    bot.answer_callback_query(call.id)
    user_id = call.from_user.id
    action = call.data.split('_')[1] 
    
    # اجرای منطق پایان و محاسبه امتیاز
    if action == "Done":
        process_daily_score(call)
        return

    # اجرای منطق خروج اختصاصی (درخواست کاربر)
    if action == "Exit":
        # 🌟 تغییر جدید: پاک کردن منو هنگام خروج برای تمیزی چت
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

    # ذخیره فعالیت جاری در حافظه موقت
    user_session_state[user_id] = {"current_activity": action}
    
    # 🌟 اصلاح ایراد ۲: به جای محو کردن دکمه‌ها، کل پیام منوی قبلی را پاک می‌کنیم تا چت خلوت شود
    try:
        bot.delete_message(chat_id=call.message.chat.id, message_id=call.message.message_id)
    except Exception:
        pass
    
    # استخراج نام فارسی و واحد از دیکشنری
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
        
        # برگرداندن به منوی شیشه‌ای فعالیت‌ها
        show_logging_interface(message)
        return

    if message.text in ["📝 ثبت فعالیت امروز", "📊 کارنامه من"]:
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
            
            # استخراج نام و واحد برای پیام‌ها
            act_info = ACTIVITY_TRANSLATIONS.get(activity, {"fa": activity, "unit": ""})
            act_name = act_info["fa"]
            act_unit = act_info["unit"]
            
            # 🌟 اعتبارسنجی ۱: جلوگیری از اعداد صفر یا منفی
            if quantity <= 0:
                msg = bot.send_message(
                    message.chat.id, 
                    "مقدار وارد شده باید بیشتر از صفر باشد. لطفاً یک عدد معتبر بفرست:"
                )
                bot.register_next_step_handler(msg, process_activity_metric)
                return
            
            # 🌟 اعتبارسنجی ۲: جلوگیری از اعداد فضایی (چک کردن سقف مجاز از فایل config)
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
                f"✅ مقدار {quantity} {act_unit} برای «{act_name}» ثبت شد."
            )
            
            # نمایش مجدد منوی فعالیت‌ها برای انتخاب کار بعدی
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
        
    total_score = min(total_score, 100.0)
        
    if total_score <= config.SCORE_THRESHOLDS["LOW_MAX"]:
        tier = "LOW"
    elif total_score <= config.SCORE_THRESHOLDS["MEDIUM_MAX"]:
        tier = "MEDIUM"
    else:
        tier = "HIGH"
        
    # 🌟 اصلاح ایراد ۱: فیلتر کردن سرکوفت‌های تکراری کاربر در طول روز
    if user_id not in user_used_roasts:
        user_used_roasts[user_id] = []
        
    available_roasts = config.ROASTS[tier]
    # پیدا کردن پیام‌هایی که کاربر امروز در این سطح هنوز ندیده است
    unseen_roasts = [r for r in available_roasts if r not in user_used_roasts[user_id]]
    
    # اگر همه پیام‌های این سطح دیده شده بودند، حافظه این سطح را ریست کن
    if not unseen_roasts:
        user_used_roasts[user_id] = [r for r in user_used_roasts[user_id] if r not in available_roasts]
        unseen_roasts = available_roasts
        
    # انتخاب یک پیام غیرتکراری
    roast_template = random.choice(unseen_roasts)
    user_used_roasts[user_id].append(roast_template) # اضافه کردن به لیست دیده‌شده‌ها
    
    final_roast = roast_template.replace("{name}", user_name)
    
    exit_markup = types.InlineKeyboardMarkup()
    exit_markup.add(types.InlineKeyboardButton("❌ خروج و بازگشت به منو", callback_data="act_Exit"))
    
    bot.edit_message_text(
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        text=f"📊 **محاسبه امتیاز روزانه انجام شد**\nمجموع امتیاز تو: {total_score:.1f} از 100\n\n_{final_roast}_",
        parse_mode="Markdown",
        reply_markup=exit_markup
    )
# ==========================================
# اجرای سرور ربات
# ==========================================

if __name__ == "__main__":
    print("Connecting to PostgreSQL Database...")
    database.init_db()
    print("Database Initialized successfully.")
    print("Bot is up and listening for inputs...")
    bot.infinity_polling()