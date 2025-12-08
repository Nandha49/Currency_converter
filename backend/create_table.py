# create_table.py - Updated with caching tables
import mysql.connector
from mysql.connector import Error
import os
import json
from dotenv import load_dotenv
from datetime import datetime

load_dotenv()

def create_tables():
    connection = None
    cursor = None
    
    try:
        # Connect to MySQL server
        connection = mysql.connector.connect(
            host=os.getenv('MYSQL_HOST', 'localhost'),
            user=os.getenv('MYSQL_USER', 'root'),
            password=os.getenv('MYSQL_PASSWORD', ''),
            database=os.getenv('MYSQL_DB', 'currency_converter'),
            port=int(os.getenv('MYSQL_PORT', 3306))
        )
        
        if connection.is_connected():
            cursor = connection.cursor()
            print(f"Connected to database: {os.getenv('MYSQL_DB', 'currency_converter')}")
            
            # 1. Create exchange_rates table for caching (NEW)
            print("Creating exchange_rates table for caching...")
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS exchange_rates (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    base_currency VARCHAR(10) NOT NULL,
                    rates JSON NOT NULL,
                    last_updated DATETIME NOT NULL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE KEY unique_base (base_currency),
                    INDEX idx_last_updated (last_updated)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """)
            print("✓ exchange_rates table created/verified")
            
            # 2. Create conversions table for history (might already exist)
            print("Creating conversions table for history...")
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS conversions (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    amount DECIMAL(15, 4) NOT NULL,
                    from_currency VARCHAR(10) NOT NULL,
                    to_currency VARCHAR(10) NOT NULL,
                    rate DECIMAL(15, 6) NOT NULL,
                    result DECIMAL(15, 4) NOT NULL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    INDEX idx_created_at (created_at),
                    INDEX idx_from_to (from_currency, to_currency)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """)
            print("✓ conversions table created/verified")
            
            # 3. Check if we already have your original tables and add them if needed
            # (Assuming you might have existing tables)
            
            # 4. Add initial cache data if table is empty
            cursor.execute("SELECT COUNT(*) FROM exchange_rates")
            count = cursor.fetchone()[0]
            
            if count == 0:
                print("No cache data found. Adding initial cached rates...")
                
                # Initial sample rates (will be updated when first API call is made)
                initial_rates = {
                    "USD": 1.0, "EUR": 1.0, "GBP": 0.85, "JPY": 149.5,
                    "AUD": 1.52, "CAD": 1.35, "CHF": 0.88, "CNY": 7.15,
                    "INR": 83.45, "SGD": 1.34, "MYR": 4.67, "THB": 35.8,
                    "KRW": 1310.5, "IDR": 15600, "PHP": 56.2, "VND": 24350,
                    "AED": 3.67, "SAR": 3.75, "RUB": 92.5, "ZAR": 18.7,
                    "NZD": 1.62, "MXN": 17.3, "BRL": 4.95, "TRY": 28.9
                }
                
                cursor.execute("""
                    INSERT INTO exchange_rates (base_currency, rates, last_updated)
                    VALUES (%s, %s, %s)
                """, ('EUR', json.dumps(initial_rates), datetime.now()))
                
                print(f"✓ Added initial cache with {len(initial_rates)} currencies")
            
            # 5. Show table status
            print("\n=== Table Status ===")
            tables = ['exchange_rates', 'conversions']
            for table in tables:
                cursor.execute(f"SELECT COUNT(*) as count FROM {table}")
                count = cursor.fetchone()[0]
                print(f"{table}: {count} rows")
            
            # 6. Show sample of cached rates
            cursor.execute("""
                SELECT base_currency, 
                       DATE_FORMAT(last_updated, '%Y-%m-%d %H:%i:%s') as last_updated,
                       JSON_LENGTH(rates) as num_currencies
                FROM exchange_rates
            """)
            
            cache_info = cursor.fetchall()
            if cache_info:
                print("\n=== Cache Information ===")
                for info in cache_info:
                    print(f"Base: {info[0]}, Last Updated: {info[1]}, Currencies: {info[2]}")
            
            connection.commit()
            print("\n✓ All tables created/verified successfully!")
            
    except Error as e:
        print(f"❌ Error: {e}")
        if connection:
            connection.rollback()
    finally:
        if cursor:
            cursor.close()
        if connection and connection.is_connected():
            connection.close()
            print("Database connection closed")


def add_contacts_table():
    """Add contacts table for storing contact form submissions"""
    try:
        connection = mysql.connector.connect(
            host=os.getenv('MYSQL_HOST', 'localhost'),
            user=os.getenv('MYSQL_USER', 'root'),
            password=os.getenv('MYSQL_PASSWORD', ''),
            database=os.getenv('MYSQL_DB', 'currency_converter')
        )
        
        cursor = connection.cursor()
        
        # Create contacts table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS contacts (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(100) NOT NULL,
                email VARCHAR(100) NOT NULL,
                message TEXT NOT NULL,
                status ENUM('new', 'read', 'replied', 'archived') DEFAULT 'new',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                INDEX idx_status (status),
                INDEX idx_created_at (created_at)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """)
        
        connection.commit()
        cursor.close()
        connection.close()
        
        print("✅ Contacts table created successfully")
        
    except Error as e:
        print(f"❌ Error creating contacts table: {e}")



# Add this function to your existing create_table.py

def add_caching_tables():
    """Add caching tables to existing database"""
    try:
        connection = mysql.connector.connect(
            host=os.getenv('MYSQL_HOST', 'localhost'),
            user=os.getenv('MYSQL_USER', 'root'),
            password=os.getenv('MYSQL_PASSWORD', ''),
            database=os.getenv('MYSQL_DB', 'currency_converter')
        )
        
        cursor = connection.cursor()
        
        # Create exchange_rates cache table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS exchange_rates (
                id INT AUTO_INCREMENT PRIMARY KEY,
                base_currency VARCHAR(10) NOT NULL,
                rates JSON NOT NULL,
                last_updated DATETIME NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                UNIQUE KEY unique_base (base_currency)
            )
        """)
        print("✓ Created exchange_rates cache table")
        
        # Update existing conversions table to include rate column if it doesn't exist
        try:
            cursor.execute("ALTER TABLE conversions ADD COLUMN IF NOT EXISTS rate DECIMAL(15, 6) NOT NULL AFTER to_currency")
            print("✓ Updated conversions table with rate column")
        except:
            pass  # Column might already exist
        
        connection.commit()
        cursor.close()
        connection.close()
        
        print("✓ Caching tables added successfully")
        
    except Error as e:
        print(f"Error adding caching tables: {e}")



def test_database_connection():
    """Test database connection and basic operations"""
    try:
        connection = mysql.connector.connect(
            host=os.getenv('MYSQL_HOST', 'localhost'),
            user=os.getenv('MYSQL_USER', 'root'),
            password=os.getenv('MYSQL_PASSWORD', ''),
            database=os.getenv('MYSQL_DB', 'currency_converter')
        )
        
        if connection.is_connected():
            print("✅ Database connection successful!")
            
            cursor = connection.cursor(dictionary=True)
            
            # Test reading from exchange_rates
            cursor.execute("SELECT * FROM exchange_rates LIMIT 1")
            result = cursor.fetchone()
            
            if result:
                print(f"✅ Cache data found: Base={result['base_currency']}, Updated={result['last_updated']}")
                
                # Parse and show a few sample rates
                rates = json.loads(result['rates'])
                sample_currencies = ['USD', 'EUR', 'GBP', 'INR', 'JPY']
                print("\nSample exchange rates:")
                for currency in sample_currencies:
                    if currency in rates:
                        print(f"  1 EUR = {rates[currency]} {currency}")
            
            cursor.close()
            connection.close()
            
    except Error as e:
        print(f"❌ Database test failed: {e}")

if __name__ == "__main__":
    print("=" * 50)
    print("Setting up Currency Converter Database with Caching")
    print("=" * 50)
    
    # Create tables
    create_tables()
    add_contacts_table()
    
    print("\n" + "=" * 50)
    print("Testing database connection...")
    print("=" * 50)
    
    # Test the connection
    test_database_connection()
    
    print("\n" + "=" * 50)
    print("Setup completed successfully!")
    print("=" * 50)
    print("\nNext steps:")
    print("1. Start your Flask app: python app.py")
    print("2. The first API call will update cached rates")
    print("3. Subsequent calls will use cached data for 24 hours")