# refresh_cache.py
import mysql.connector
import json
from datetime import datetime, timedelta
import os
from dotenv import load_dotenv

load_dotenv()

def refresh_cache():
    try:
        connection = mysql.connector.connect(
            host=os.getenv('MYSQL_HOST', 'localhost'),
            user=os.getenv('MYSQL_USER', 'root'),
            password=os.getenv('MYSQL_PASSWORD', ''),
            database=os.getenv('MYSQL_DB', 'currency_converter')
        )
        
        cursor = connection.cursor()
        
        # Mark cache as expired by setting last_updated to 25 hours ago
        expired_time = datetime.now() - timedelta(hours=25)
        
        cursor.execute("""
            UPDATE exchange_rates 
            SET last_updated = %s 
            WHERE base_currency = 'EUR'
        """, (expired_time,))
        
        connection.commit()
        print("✓ Cache marked as expired. Next API call will fetch fresh data.")
        
        cursor.close()
        connection.close()
        
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    refresh_cache()