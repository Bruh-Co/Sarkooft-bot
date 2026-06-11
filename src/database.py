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
    conn = get_conn()
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            telegram_id BIGINT PRIMARY KEY,
            name VARCHAR(255) NOT NULL,
            age INTEGER NOT NULL
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS daily_logs (
            id SERIAL PRIMARY KEY,
            telegram_id BIGINT,
            log_date DATE,
            activity_type VARCHAR(255),
            quantity REAL,
            UNIQUE(telegram_id, log_date, activity_type)
        )
    ''')
    
    conn.commit()
    cursor.close()
    conn.close()

def register_user(telegram_id, name, age):
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO users (telegram_id, name, age) 
        VALUES (%s, %s, %s)
        ON CONFLICT (telegram_id) 
        DO UPDATE SET name = EXCLUDED.name, age = EXCLUDED.age
    ''', (telegram_id, name, age))
    conn.commit()
    cursor.close()
    conn.close()

def get_user(telegram_id):
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute("SELECT name, age FROM users WHERE telegram_id = %s", (telegram_id,))
    user = cursor.fetchone()
    cursor.close()
    conn.close()
    return user

def log_activity(telegram_id, activity_type, quantity):
    conn = get_conn()
    cursor = conn.cursor()
    # استفاده از تابع جدید به جای تاریخ سرور
    today_str = get_today_str() 
    
    cursor.execute('''
        INSERT INTO daily_logs (telegram_id, log_date, activity_type, quantity)
        VALUES (%s, %s, %s, %s)
        ON CONFLICT (telegram_id, log_date, activity_type) 
        DO UPDATE SET quantity = daily_logs.quantity + EXCLUDED.quantity
    ''', (telegram_id, today_str, activity_type, quantity))
    
    conn.commit()
    cursor.close()
    conn.close()

def get_daily_logs(telegram_id):
    conn = get_conn()
    cursor = conn.cursor()
    today_str = get_today_str()
    
    cursor.execute(
        "SELECT activity_type, quantity FROM daily_logs WHERE telegram_id = %s AND log_date = %s",
        (telegram_id, today_str)
    )
    logs = cursor.fetchall()
    cursor.close()
    conn.close()
    return logs