# database.py
import os
import sys
import psycopg2
from datetime import datetime
import zoneinfo  

DATABASE_URL = os.environ.get("DATABASE_URL")

def get_conn():
    """Creates a connection bridge between our application and the database."""
    if not DATABASE_URL:
        print("Critical error: The DATABASE_URL variable is not set.")
        sys.exit(1)
    return psycopg2.connect(DATABASE_URL)

def get_today_str():
    """Calculates today's exact date based on the Iran timezone."""
    tehran_tz = zoneinfo.ZoneInfo("Asia/Tehran")
    # Gets the current time in Tehran, extracts only the date part, and converts it to a string
    return datetime.now(tehran_tz).date().isoformat()

def init_db():
    """Creates database tables with daily date support."""
    conn = get_conn()
    cur = conn.cursor()
    
    # Users table (using telegram_id which already exists in your database)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            telegram_id BIGINT PRIMARY KEY,
            name VARCHAR(100),
            age INT
        );
    """)
    
    # Activity logging table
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
    # Search based on telegram_id
    cursor.execute("SELECT name, age FROM users WHERE telegram_id = %s", (user_id,))
    user = cursor.fetchone()
    cursor.close()
    conn.close()
    return user

def log_activity(user_id, activity, quantity):
    """Logs or updates an activity specifically for today's date in Iran."""
    today = get_today_str() # Getting today's exact date in Tehran
    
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
    """Retrieves logged activities specifically for today, Iran time."""
    today = get_today_str() # Getting today's exact date in Tehran
    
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

def get_total_stats():
    """Retrieves total users and total logs for the admin panel."""
    conn = get_conn()
    cur = conn.cursor()
    
    # Count all registered users
    cur.execute("SELECT COUNT(*) FROM users;")
    total_users = cur.fetchone()[0]
    
    # Count all logged activities
    cur.execute("SELECT COUNT(*) FROM daily_logs;")
    total_logs = cur.fetchone()[0]
    
    cur.close()
    conn.close()
    return total_users, total_logs

