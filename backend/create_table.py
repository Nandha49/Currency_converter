# create_table.py - Database setup for Currency Converter
import mysql.connector
from mysql.connector import Error
import os
import json
from dotenv import load_dotenv
from datetime import datetime

load_dotenv()

def get_db_connection():
    """Get database connection from environment variables"""
    try:
        connection = mysql.connector.connect(
            host=os.getenv('MYSQL_HOST', 'localhost'),
            user=os.getenv('MYSQL_USER', 'root'),
            password=os.getenv('MYSQL_PASSWORD', ''),
            database=os.getenv('MYSQL_DB', 'currency_converter'),
            port=int(os.getenv('MYSQL_PORT', 3306))
        )
        return connection
    except Error as e:
        print(f"❌ Database connection error: {e}")
        return None

def create_tables():
    """Create all necessary tables for the application"""
    connection = None
    cursor = None
    
    try:
        connection = get_db_connection()
        if not connection:
            print("❌ Failed to connect to database")
            return False
        
        if connection.is_connected():
            cursor = connection.cursor()
            db_name = os.getenv('MYSQL_DB', 'currency_converter')
            print(f"Connected to database: {db_name}")
            
            # 1. Create exchange_rates table for caching
            print("\n📊 Creating exchange_rates table...")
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
            print("✅ exchange_rates table created/verified")
            
            # 2. Create conversions table for history
            print("\n📈 Creating conversions table...")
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
            print("✅ conversions table created/verified")
            
            # 3. Create contacts table for contact form submissions
            print("\n📧 Creating contacts table...")
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS contacts (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    name VARCHAR(100) NOT NULL,
                    email VARCHAR(100) NOT NULL,
                    message TEXT NOT NULL,
                    status ENUM('new', 'read', 'replied', 'archived') DEFAULT 'new',
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    INDEX idx_email (email),
                    INDEX idx_status (status),
                    INDEX idx_created_at (created_at)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """)
            print("✅ contacts table created/verified")
            
            # 4. Create api_usage table for tracking API calls
            print("\n📊 Creating api_usage table...")
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS api_usage (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    endpoint VARCHAR(50) NOT NULL,
                    call_time DATETIME NOT NULL,
                    success BOOLEAN DEFAULT TRUE,
                    response_time_ms INT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    INDEX idx_endpoint (endpoint),
                    INDEX idx_call_time (call_time)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """)
            print("✅ api_usage table created/verified")
            
            # 5. Add initial cache data if exchange_rates table is empty
            print("\n💾 Checking for initial cache data...")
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
                
                print(f"✅ Added initial cache with {len(initial_rates)} currencies")
            
            connection.commit()
            
            # 6. Show table status
            print("\n" + "=" * 50)
            print("📋 TABLE STATUS")
            print("=" * 50)
            
            tables = ['exchange_rates', 'conversions', 'contacts', 'api_usage']
            for table in tables:
                cursor.execute(f"SELECT COUNT(*) as count FROM {table}")
                count = cursor.fetchone()[0]
                status = "✅" if count >= 0 else "❌"
                print(f"{status} {table}: {count} rows")
            
            print("\n✅ All tables created/verified successfully!")
            return True
            
    except Error as e:
        print(f"❌ Error: {e}")
        if connection:
            connection.rollback()
        return False
    finally:
        if cursor:
            cursor.close()
        if connection and connection.is_connected():
            connection.close()

def test_database_connection():
    """Test database connection and show configuration"""
    print("\n" + "=" * 50)
    print("🔍 TESTING DATABASE CONNECTION")
    print("=" * 50)
    
    try:
        # Show database configuration
        print("\n📝 Database Configuration:")
        print(f"   Host: {os.getenv('MYSQL_HOST', 'localhost')}")
        print(f"   Port: {os.getenv('MYSQL_PORT', 3306)}")
        print(f"   Database: {os.getenv('MYSQL_DB', 'currency_converter')}")
        print(f"   User: {os.getenv('MYSQL_USER', 'root')}")
        
        connection = get_db_connection()
        if not connection:
            print("\n❌ Failed to connect to database")
            return False
        
        if connection.is_connected():
            print("\n✅ Database connection successful!")
            
            cursor = connection.cursor(dictionary=True)
            
            # Test reading from exchange_rates
            cursor.execute("SELECT * FROM exchange_rates LIMIT 1")
            result = cursor.fetchone()
            
            if result:
                print(f"\n💾 Cache data found:")
                print(f"   Base Currency: {result['base_currency']}")
                print(f"   Last Updated: {result['last_updated']}")
                
                # Parse and show a few sample rates
                rates = json.loads(result['rates'])
                print(f"\n💱 Sample exchange rates (1 EUR =):")
                
                sample_currencies = ['USD', 'GBP', 'INR', 'JPY', 'AUD', 'CAD']
                for currency in sample_currencies:
                    if currency in rates:
                        print(f"   {currency}: {rates[currency]}")
            
            cursor.close()
            connection.close()
            
            return True
            
    except Error as e:
        print(f"\n❌ Database test failed: {e}")
        return False

def check_environment_variables():
    """Check if required environment variables are set"""
    print("\n" + "=" * 50)
    print("🔧 ENVIRONMENT VARIABLES CHECK")
    print("=" * 50)
    
    required_vars = ['MYSQL_HOST', 'MYSQL_USER', 'MYSQL_PASSWORD', 'MYSQL_DB']
    optional_vars = ['MYSQL_PORT', 'FIXER_API_KEY', 'SMTP_USERNAME', 'SMTP_PASSWORD']
    
    print("\nRequired Variables:")
    for var in required_vars:
        value = os.getenv(var)
        if value:
            print(f"✅ {var}: Set")
        else:
            print(f"❌ {var}: Not set (using default)")
    
    print("\nOptional Variables:")
    for var in optional_vars:
        value = os.getenv(var)
        if value:
            print(f"✅ {var}: Set")
        else:
            print(f"⚠️  {var}: Not set")
    
    print(f"\n📁 .env file: {os.path.abspath('.env')}")

if __name__ == "__main__":
    print("=" * 60)
    print("🚀 CURRENCY CONVERTER DATABASE SETUP")
    print("=" * 60)
    
    # Check environment variables
    check_environment_variables()
    
    # Create tables
    success = create_tables()
    
    if success:
        # Test connection
        test_database_connection()
        
        print("\n" + "=" * 60)
        print("🎉 SETUP COMPLETED SUCCESSFULLY!")
        print("=" * 60)
        
        print("\n📝 Next Steps:")
        print("1. Start your Flask app: python app.py")
        print("2. Visit: http://localhost:8000")
        print("3. The first API call will update cached rates")
        print("4. Subsequent calls will use cached data for 24 hours")
        print("\n📧 Contact Form Features:")
        print("   • Form submissions saved to 'contacts' table")
        print("   • Email notifications configured via SMTP")
        print("   • Rate limiting (max 2 submissions/hour per email)")
    else:
        print("\n" + "=" * 60)
        print("❌ SETUP FAILED")
        print("=" * 60)
        print("\n🔧 Troubleshooting:")
        print("1. Check if MySQL server is running")
        print("2. Verify database credentials in .env file")
        print("3. Ensure database 'currency_converter' exists")
        print("4. Check firewall settings for port 3306")
        
    print("\n" + "=" * 60)