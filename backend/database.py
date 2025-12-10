# database.py - Database connection and utilities
import mysql.connector
from mysql.connector import Error
import json
from datetime import datetime
from flask import current_app

def get_db_connection():
    """Get database connection using app config"""
    try:
        return mysql.connector.connect(
            host=current_app.config['MYSQL_HOST'],
            user=current_app.config['MYSQL_USER'],
            password=current_app.config['MYSQL_PASSWORD'],
            database=current_app.config['MYSQL_DB'],
            port=int(current_app.config['MYSQL_PORT'])
        )
    except Error as err:
        print(f"Database connection error: {err}")
        return None

def log_api_usage(endpoint, success=True, response_time=None):
    """Log API usage to database"""
    try:
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor()
            query = """
            INSERT INTO api_usage (endpoint, call_time, success, response_time_ms)
            VALUES (%s, %s, %s, %s)
            """
            cursor.execute(query, (endpoint, datetime.now(), success, response_time))
            conn.commit()
            cursor.close()
            conn.close()
    except Exception as e:
        print(f"Error logging API usage: {e}")

def log_conversion(amount, from_currency, to_currency, rate, result):
    """Log conversion to database"""
    try:
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor()
            query = """
            INSERT INTO conversions (amount, from_currency, to_currency, rate, result, created_at)
            VALUES (%s, %s, %s, %s, %s, %s)
            """
            cursor.execute(query, (amount, from_currency, to_currency, rate, result, datetime.now()))
            conn.commit()
            cursor.close()
            conn.close()
    except Exception as e:
        print(f"Database logging error: {e}")