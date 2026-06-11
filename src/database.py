# database.py
import os
import sys
import psycopg2
from datetime import datetime
import zoneinfo  # کتابخانه پیش‌فرض پایتون برای مدیریت منطقه زمانی

DATABASE_URL = os.environ.get("DATABASE_URL")

def get_conn():
    """این تابع یک پل ارتباطی بین برنامه ما و دیتابیس می‌سازد."""
    if not DATABASE_URL:
        print("خطای حیاتی: متغیر DATABASE_URL تنظیم نشده است.")
        sys.exit(1)
    return psycopg2.connect(DATABASE_URL)

def get_today_str():
    """محاسبه دقیق تاریخ امروز بر اساس منطقه زمانی ایران"""
    tehran_tz = zoneinfo.ZoneInfo("Asia/Tehran")
    # زمان فعلی در تهران را می‌گیرد، فقط بخش تاریخش را جدا می‌کند و به متن تبدیل می‌کند
    return datetime.now(tehran_tz).date().isoformat()

def init_db():
    """ساخت جداول دیتابیس با پشتیبانی از تاریخ روزانه"""
    conn = get_conn()
    cur = conn.cursor()
    
    # جدول کاربران (استفاده از telegram_id که از قبل در دیتابیس شما وجود دارد)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            telegram_id BIGINT PRIMARY KEY,
            name VARCHAR(100),
            age INT
        );
    """)
    
    # جدول ثبت فعالیت‌ها
    cur.execute("""
        CREATE TABLE IF NOT EXISTS daily_logs (
            user_id BIGINT,
            activity VARCHAR(50),
            quantity FLOAT,
            log_date DATE,
            PRIMARY KEY (user_id, activity, log_date)
        );
    """)
    
    conn.commit()
    cur.close()
    conn.close()

def register_user(user_id, name, age):
    conn = get_conn()
    cursor = conn.cursor()
    # در دستورات SQL از telegram_id استفاده می‌کنیم تا با دیتابیس همخوانی داشته باشد
    cursor.execute('''
        INSERT INTO users (telegram_id, name, age) 
        VALUES (%s, %s, %s)
        ON CONFLICT (telegram_id) 
        DO UPDATE SET name = EXCLUDED.name, age = EXCLUDED.age
    ''', (user_id, name, age))
    conn.commit()
    cursor.close()
    conn.close()

def get_user(user_id):
    conn = get_conn()
    cursor = conn.cursor()
    # جستجو بر اساس telegram_id
    cursor.execute("SELECT name, age FROM users WHERE telegram_id = %s", (user_id,))
    user = cursor.fetchone()
    cursor.close()
    conn.close()
    return user

def log_activity(user_id, activity, quantity):
    """ثبت یا به‌روزرسانی فعالیت فقط برای تاریخ امروز ایران"""
    today = get_today_str() # گرفتن تاریخ دقیق امروز تهران
    
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO daily_logs (user_id, activity, quantity, log_date)
        VALUES (%s, %s, %s, %s)
        ON CONFLICT (user_id, activity, log_date) 
        DO UPDATE SET quantity = daily_logs.quantity + EXCLUDED.quantity;
    """, (user_id, activity, quantity, today))
    conn.commit()
    cur.close()
    conn.close()

def get_daily_logs(user_id):
    """گرفتن فعالیت‌های ثبت شده فقط و فقط برای امروز به وقت ایران"""
    today = get_today_str() # گرفتن تاریخ دقیق امروز تهران
    
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT activity, quantity FROM daily_logs 
        WHERE user_id = %s AND log_date = %s;
    """, (user_id, today))
    logs = cur.fetchall()
    cur.close()
    conn.close()
    return logs