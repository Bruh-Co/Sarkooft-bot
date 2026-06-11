# config.py
import json
import os
import sys

# ۱. وزن امتیازات 
SCORE_WEIGHTS = {
    "Study": 10,       
    "Work": 5,         
    "Exercise": 0.5,   
    "Reading": 1,      
    "Learning": 10,    
    "Project": 12      
}

# ۲. مرز امتیازات (قوانین سخت‌گیری ربات)
SCORE_THRESHOLDS = {
    "LOW_MAX": 15,    # امتیاز ۱۵ و کمتر = ضعیف
    "MEDIUM_MAX": 45  # امتیاز بین ۱۵ تا ۴۵ = متوسط
                      # بیشتر از ۴۵ = عالی (مشکوک!)
}

# ۳. مسیردهی و خواندن پیام‌ها
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
JSON_PATH = os.path.join(BASE_DIR, "roasts.json")

# ۴. سیستم جلوگیری از خطا هنگام خواندن فایل
try:
    with open(JSON_PATH, "r", encoding="utf-8") as file:
        ROASTS = json.load(file)
except FileNotFoundError:
    print("خطای حیاتی: فایل roasts.json پیدا نشد! لطفاً مطمئن شو این فایل دقیقاً کنار config.py قرار دارد.")
    sys.exit(1) # متوقف کردن برنامه تا زمانی که مشکل حل بشه
except json.JSONDecodeError:
    print("خطای حیاتی: فایل roasts.json مشکل ساختاری دارد (مثلاً یک ویرگول جا افتاده). لطفاً فایل را چک کن.")
    sys.exit(1)