import os
import sys
from psycopg2 import pool  # Imported for connection pooling
from datetime import datetime
import zoneinfo  

DATABASE_URL = os.environ.get("DATABASE_URL")

if not DATABASE_URL:
    print("Critical error: The DATABASE_URL variable is not set.")
    sys.exit(1)

# Initialize a thread-safe connection pool (min 1, max 10 active connections)
try:
    connection_pool = pool.ThreadedConnectionPool(1, 10, DATABASE_URL)
    print("Database connection pool initialized successfully.")
except Exception as e:
    print(f"Critical error: Failed to create database connection pool: {e}")
    sys.exit(1)

def get_conn():
    """Fetches a reusable connection from the connection pool."""
    return connection_pool.getconn()

def put_conn(conn):
    """Returns a connection back to the pool instead of closing it physically."""
    connection_pool.putconn(conn)

def get_today_str():
    """Calculates today's exact date based on the Iran timezone."""
    tehran_tz = zoneinfo.ZoneInfo("Asia/Tehran")
    return datetime.now(tehran_tz).date().isoformat()

def init_db():
    """Creates database tables with daily date support."""
    conn = get_conn()
    try:
        cur = conn.cursor()
        # Users table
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
    finally:
        put_conn(conn)  # Return connection to the pool

def register_user(user_id, name, age):
    conn = get_conn()
    try:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO users (telegram_id, name, age) 
            VALUES (%s, %s, %s)
            ON CONFLICT (telegram_id) 
            DO UPDATE SET name = EXCLUDED.name, age = EXCLUDED.age
        ''', (user_id, name, age))
        conn.commit()
        cursor.close()
    finally:
        put_conn(conn)

def get_user(user_id):
    conn = get_conn()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT name, age FROM users WHERE telegram_id = %s", (user_id,))
        user = cursor.fetchone()
        cursor.close()
        return user
    finally:
        put_conn(conn)

def log_activity(user_id, activity, quantity):
    """Logs or updates an activity specifically for today's date in Iran."""
    today = get_today_str()
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO daily_logs (user_id, activity, quantity, log_date)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (user_id, activity, log_date) 
            DO UPDATE SET quantity = daily_logs.quantity + EXCLUDED.quantity;
        """, (user_id, activity, quantity, today))
        conn.commit()
        cur.close()
    finally:
        put_conn(conn)

def get_daily_logs(user_id):
    """Retrieves logged activities specifically for today, Iran time."""
    today = get_today_str()
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT activity, quantity FROM daily_logs 
            WHERE user_id = %s AND log_date = %s;
        """, (user_id, today))
        logs = cur.fetchall()
        cur.close()
        return logs
    finally:
        put_conn(conn)

def get_total_stats():
    """Retrieves total users and total logs for the admin panel."""
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM users;")
        total_users = cur.fetchone()[0]
        
        cur.execute("SELECT COUNT(*) FROM daily_logs;")
        total_logs = cur.fetchone()[0]
        cur.close()
        return total_users, total_logs
    finally:
        put_conn(conn)