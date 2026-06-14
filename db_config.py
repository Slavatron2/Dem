import mysql.connector
from mysql.connector import Error

DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '1234',  # Укажи свой пароль
    'database': 'shoestore',
    'port': 3306
}

def get_connection():
    try:
        return mysql.connector.connect(**DB_CONFIG)
    except Error as e:
        print(f"Ошибка: {e}")
        return None

def execute_query(query, params=None, fetch=False, commit=False):
    conn = get_connection()
    if not conn:
        return None if not fetch else []
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(query, params or ())
        if fetch:
            return cursor.fetchall()
        if commit:
            conn.commit()
            return cursor.lastrowid
    except Error as e:
        print(f"Ошибка: {e}")
        if commit:
            conn.rollback()
        return None if not fetch else []
    finally:
        cursor.close()
        conn.close()