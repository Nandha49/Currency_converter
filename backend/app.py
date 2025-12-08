# # app.py - Backend Flask app
# from flask import Flask, jsonify, request
# from flask_cors import CORS
# import requests
# import os
# from dotenv import load_dotenv
# import mysql.connector
# from datetime import datetime

# # Load environment variables
# load_dotenv()

# app = Flask(__name__)
# CORS(app)  # Enable CORS for all routes

# # Get environment variables
# FIXER_API_KEY = os.getenv('FIXER_API_KEY')
# MYSQL_HOST = os.getenv('MYSQL_HOST', 'localhost')
# MYSQL_USER = os.getenv('MYSQL_USER', 'root')
# MYSQL_PASSWORD = os.getenv('MYSQL_PASSWORD', '')
# MYSQL_DB = os.getenv('MYSQL_DB', 'currency_converter')
# MYSQL_PORT = os.getenv('MYSQL_PORT', 3306)

# # Database connection function
# def get_db_connection():
#     return mysql.connector.connect(
#         host=MYSQL_HOST,
#         user=MYSQL_USER,
#         password=MYSQL_PASSWORD,
#         database=MYSQL_DB,
#         port=MYSQL_PORT
#     )

# @app.route('/symbols', methods=['GET'])
# def get_symbols():
#     try:
#         response = requests.get(f'http://data.fixer.io/api/symbols?access_key={FIXER_API_KEY}')
#         symbols = response.json().get('symbols', {})
#         return jsonify(symbols)
#     except Exception as e:
#         return jsonify({'error': str(e)}), 500

# @app.route('/convert', methods=['POST'])
# def convert():
#     try:
#         data = request.json
#         amount = float(data['amount'])
#         from_currency = data['from']
#         to_currency = data['to']
        
#         # Fetch latest rates
#         response = requests.get(f'http://data.fixer.io/api/latest?access_key={FIXER_API_KEY}')
#         rates = response.json().get('rates', {})
        
#         if from_currency not in rates or to_currency not in rates:
#             return jsonify({'error': 'Invalid currency code'}), 400
        
#         # Convert to EUR first (Fixer base currency is EUR)
#         amount_in_eur = amount / rates[from_currency]
#         result = amount_in_eur * rates[to_currency]
        
#         # Log conversion to database
#         log_conversion(amount, from_currency, to_currency, result)
        
#         return jsonify({'result': round(result, 4)})
#     except Exception as e:
#         return jsonify({'error': str(e)}), 500

# def log_conversion(amount, from_currency, to_currency, result):
#     try:
#         conn = get_db_connection()
#         cursor = conn.cursor()
#         query = """
#         INSERT INTO conversions (amount, from_currency, to_currency, result, created_at)
#         VALUES (%s, %s, %s, %s, %s)
#         """
#         cursor.execute(query, (amount, from_currency, to_currency, result, datetime.now()))
#         conn.commit()
#         cursor.close()
#         conn.close()
#     except Exception as e:
#         print(f"Database error: {e}")

# @app.route('/conversions', methods=['GET'])
# def get_conversions():
#     try:
#         conn = get_db_connection()
#         cursor = conn.cursor(dictionary=True)
#         cursor.execute("SELECT * FROM conversions ORDER BY created_at DESC LIMIT 10")
#         conversions = cursor.fetchall()
#         cursor.close()
#         conn.close()
#         return jsonify(conversions)
#     except Exception as e:
#         return jsonify({'error': str(e)}), 500

# if __name__ == '__main__':
#     # Use environment variable or default to 0.0.0.0:5000
#     host = os.getenv('FLASK_RUN_HOST', '0.0.0.0')
#     port = int(os.getenv('FLASK_RUN_PORT', 5000))
#     app.run(host=host, port=port, debug=True)





from flask import Flask, jsonify, request
from flask_cors import CORS
import requests
import os
import re
from dotenv import load_dotenv
import mysql.connector
from datetime import datetime, timedelta
import json

# Load environment variables
load_dotenv()

app = Flask(__name__)
CORS(app)

# Get environment variables
FIXER_API_KEY = os.getenv('FIXER_API_KEY')
MYSQL_HOST = os.getenv('MYSQL_HOST', 'localhost')
MYSQL_USER = os.getenv('MYSQL_USER', 'root')
MYSQL_PASSWORD = os.getenv('MYSQL_PASSWORD', '')
MYSQL_DB = os.getenv('MYSQL_DB', 'currency_converter')
MYSQL_PORT = os.getenv('MYSQL_PORT', 3306)

# Database connection function
def get_db_connection():
    try:
        return mysql.connector.connect(
            host=MYSQL_HOST,
            user=MYSQL_USER,
            password=MYSQL_PASSWORD,
            database=MYSQL_DB,
            port=int(MYSQL_PORT)
        )
    except mysql.connector.Error as err:
        print(f"Database connection error: {err}")
        return None

# # Create database tables if they don't exist
# def create_tables():
#     try:
#         conn = get_db_connection()
#         if conn:
#             cursor = conn.cursor()
            
#             # Create exchange_rates table for caching
#             cursor.execute("""
#                 CREATE TABLE IF NOT EXISTS exchange_rates (
#                     id INT AUTO_INCREMENT PRIMARY KEY,
#                     base_currency VARCHAR(10) NOT NULL,
#                     rates JSON NOT NULL,
#                     last_updated DATETIME NOT NULL,
#                     created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
#                     UNIQUE KEY unique_base (base_currency)
#                 )
#             """)
            
#             # Create conversions table for history
#             cursor.execute("""
#                 CREATE TABLE IF NOT EXISTS conversions (
#                     id INT AUTO_INCREMENT PRIMARY KEY,
#                     amount DECIMAL(15, 4) NOT NULL,
#                     from_currency VARCHAR(10) NOT NULL,
#                     to_currency VARCHAR(10) NOT NULL,
#                     rate DECIMAL(15, 6) NOT NULL,
#                     result DECIMAL(15, 4) NOT NULL,
#                     created_at DATETIME DEFAULT CURRENT_TIMESTAMP
#                 )
#             """)
            
#             # Create api_usage table to track API calls
#             cursor.execute("""
#                 CREATE TABLE IF NOT EXISTS api_usage (
#                     id INT AUTO_INCREMENT PRIMARY KEY,
#                     endpoint VARCHAR(50) NOT NULL,
#                     call_time DATETIME NOT NULL,
#                     success BOOLEAN DEFAULT TRUE,
#                     response_time_ms INT,
#                     created_at DATETIME DEFAULT CURRENT_TIMESTAMP
#                 )
#             """)
            
#             conn.commit()
#             cursor.close()
#             conn.close()
#             print("Tables created/verified successfully")
#     except Exception as e:
#         print(f"Error creating tables: {e}")

# # Initialize tables on startup
# create_tables()


def is_valid_email(email):
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

@app.route('/contact/submit', methods=['POST'])
def submit_contact():
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        name = data.get('name', '').strip()
        email = data.get('email', '').strip().lower()
        message = data.get('message', '').strip()
        
        # Validation
        if not name or len(name) < 2:
            return jsonify({'error': 'Name must be at least 2 characters'}), 400
        
        if not email or not is_valid_email(email):
            return jsonify({'error': 'Valid email is required'}), 400
        
        if not message or len(message) < 10:
            return jsonify({'error': 'Message must be at least 10 characters'}), 400
        
        if len(message) > 2000:
            return jsonify({'error': 'Message too long (max 2000 characters)'}), 400
        
        # Save to database
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
        
        cursor = conn.cursor()
        query = """
        INSERT INTO contacts (name, email, message, status)
        VALUES (%s, %s, %s, 'new')
        """
        
        cursor.execute(query, (name, email, message))
        conn.commit()
        contact_id = cursor.lastrowid
        
        cursor.close()
        conn.close()
        
        # Log API usage
        log_api_usage('contact_submit', True)
        
        print(f"✅ Contact form submitted by {name} ({email})")
        
        return jsonify({
            'success': True,
            'message': 'Thank you for your message! We will get back to you soon.',
            'contact_id': contact_id,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        print(f"❌ Error in contact submission: {e}")
        log_api_usage('contact_submit', False)
        return jsonify({'error': 'Failed to submit contact form'}), 500

# Admin endpoint to view contacts (optional - for admin panel)
@app.route('/admin/contacts', methods=['GET'])
def get_contacts():
    # Add authentication in production
    try:
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
        
        cursor = conn.cursor(dictionary=True)
        
        # Get query parameters
        status = request.args.get('status', 'new')
        limit = int(request.args.get('limit', 50))
        offset = int(request.args.get('offset', 0))
        
        query = """
        SELECT id, name, email, message, status,
               DATE_FORMAT(created_at, '%Y-%m-%d %H:%i:%s') as created_at,
               DATE_FORMAT(updated_at, '%Y-%m-%d %H:%i:%s') as updated_at
        FROM contacts
        WHERE status = %s
        ORDER BY created_at DESC
        LIMIT %s OFFSET %s
        """
        
        cursor.execute(query, (status, limit, offset))
        contacts = cursor.fetchall()
        
        # Get total count
        cursor.execute("SELECT COUNT(*) as total FROM contacts WHERE status = %s", (status,))
        total = cursor.fetchone()['total']
        
        cursor.close()
        conn.close()
        
        log_api_usage('get_contacts', True)
        
        return jsonify({
            'contacts': contacts,
            'total': total,
            'status': status,
            'limit': limit,
            'offset': offset
        })
        
    except Exception as e:
        print(f"❌ Error fetching contacts: {e}")
        log_api_usage('get_contacts', False)
        return jsonify({'error': str(e)}), 500

# Admin endpoint to update contact status
@app.route('/admin/contacts/<int:contact_id>', methods=['PUT'])
def update_contact(contact_id):
    # Add authentication in production
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        status = data.get('status', '').strip()
        valid_statuses = ['new', 'read', 'replied', 'archived']
        
        if status not in valid_statuses:
            return jsonify({'error': f'Invalid status. Must be one of: {valid_statuses}'}), 400
        
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
        
        cursor = conn.cursor()
        query = "UPDATE contacts SET status = %s WHERE id = %s"
        cursor.execute(query, (status, contact_id))
        
        if cursor.rowcount == 0:
            cursor.close()
            conn.close()
            return jsonify({'error': 'Contact not found'}), 404
        
        conn.commit()
        cursor.close()
        conn.close()
        
        log_api_usage('update_contact', True)
        
        return jsonify({
            'success': True,
            'message': f'Contact status updated to {status}',
            'contact_id': contact_id
        })
        
    except Exception as e:
        print(f"❌ Error updating contact: {e}")
        log_api_usage('update_contact', False)
        return jsonify({'error': str(e)}), 500

# Statistics endpoint
@app.route('/contact/stats', methods=['GET'])
def contact_stats():
    try:
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
        
        cursor = conn.cursor(dictionary=True)
        
        # Get contact statistics
        cursor.execute("""
            SELECT 
                COUNT(*) as total_contacts,
                SUM(CASE WHEN status = 'new' THEN 1 ELSE 0 END) as new_contacts,
                SUM(CASE WHEN status = 'read' THEN 1 ELSE 0 END) as read_contacts,
                SUM(CASE WHEN status = 'replied' THEN 1 ELSE 0 END) as replied_contacts,
                SUM(CASE WHEN status = 'archived' THEN 1 ELSE 0 END) as archived_contacts,
                DATE(created_at) as date,
                COUNT(*) as daily_count
            FROM contacts
            WHERE created_at >= DATE_SUB(NOW(), INTERVAL 30 DAY)
            GROUP BY DATE(created_at)
            ORDER BY date DESC
        """)
        
        stats = cursor.fetchall()
        
        # Get recent contacts
        cursor.execute("""
            SELECT name, email, status, created_at
            FROM contacts
            ORDER BY created_at DESC
            LIMIT 5
        """)
        
        recent = cursor.fetchall()
        
        cursor.close()
        conn.close()
        
        return jsonify({
            'stats': stats,
            'recent': recent,
            'period': '30_days'
        })
        
    except Exception as e:
        print(f"❌ Error getting contact stats: {e}")
        return jsonify({'error': str(e)}), 500
    

    
# Track API usage
def log_api_usage(endpoint, success=True, response_time=None):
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

# Function to get cached rates or fetch from API
def get_exchange_rates(base_currency='EUR'):  # Changed default to EUR
    start_time = datetime.now()
    try:
        conn = get_db_connection()
        if not conn:
            log_api_usage('get_exchange_rates', False)
            return None
            
        cursor = conn.cursor(dictionary=True)
        
        # Check if we have recent cached rates (within last 24 hours)
        cursor.execute("""
            SELECT rates, last_updated 
            FROM exchange_rates 
            WHERE base_currency = %s 
            AND last_updated >= %s
        """, (base_currency, datetime.now() - timedelta(hours=24)))
        
        cached_data = cursor.fetchone()
        
        if cached_data:
            print(f"✅ Using cached rates for {base_currency} from {cached_data['last_updated']}")
            rates = json.loads(cached_data['rates'])
            cursor.close()
            conn.close()
            
            # Log cache hit
            log_api_usage('cache_hit', True, (datetime.now() - start_time).microseconds // 1000)
            return rates
        
        # If no cached data or it's old, fetch from API
        print(f"🔄 Fetching fresh rates for {base_currency} from API")
        try:
            # NOTE: Free Fixer API only allows base=EUR
            # If base_currency is not EUR, we need to handle conversion
            if base_currency != 'EUR':
                print(f"⚠️  Free API only supports EUR base. Will fetch EUR rates and convert.")
            
            response = requests.get(
                f'http://data.fixer.io/api/latest?access_key={FIXER_API_KEY}',
                timeout=10
            )
            
            response_time = (datetime.now() - start_time).microseconds // 1000
            
            if response.status_code == 200:
                data = response.json()
                if data.get('success'):
                    rates = data.get('rates', {})
                    
                    # Cache the rates in database
                    cursor.execute("""
                        INSERT INTO exchange_rates (base_currency, rates, last_updated)
                        VALUES (%s, %s, %s)
                        ON DUPLICATE KEY UPDATE
                        rates = VALUES(rates),
                        last_updated = VALUES(last_updated)
                    """, (base_currency, json.dumps(rates), datetime.now()))
                    
                    conn.commit()
                    cursor.close()
                    conn.close()
                    
                    # Log successful API call
                    log_api_usage('fixer_api', True, response_time)
                    print(f"✅ Successfully fetched and cached {len(rates)} rates")
                    return rates
                else:
                    print(f"❌ Fixer API error: {data.get('error', {}).get('info', 'Unknown error')}")
                    log_api_usage('fixer_api', False, response_time)
            else:
                print(f"❌ HTTP error: {response.status_code}")
                log_api_usage('fixer_api', False, response_time)
                
        except requests.exceptions.RequestException as e:
            print(f"❌ API request failed: {e}")
            log_api_usage('fixer_api', False)
        
        # If API fails, try to use any cached data (even if old)
        cursor.execute("""
            SELECT rates FROM exchange_rates 
            WHERE base_currency = %s 
            ORDER BY last_updated DESC LIMIT 1
        """, (base_currency,))
        
        old_cached = cursor.fetchone()
        if old_cached:
            print(f"⚠️  API failed, using old cached rates for {base_currency}")
            rates = json.loads(old_cached['rates'])
            cursor.close()
            conn.close()
            
            # Log cache fallback
            log_api_usage('cache_fallback', True)
            return rates
            
        cursor.close()
        conn.close()
        return None
        
    except Exception as e:
        print(f"❌ Error in get_exchange_rates: {e}")
        log_api_usage('get_exchange_rates', False)
        return None

@app.route('/')
def index():
    return jsonify({
        'message': 'Currency Converter API with Caching',
        'status': 'running',
        'cache_enabled': True,
        'api_limit': '100 calls/day',
        'cache_duration': '24 hours',
        'endpoints': {
            '/': 'GET - API info',
            '/symbols': 'GET - Get all currency symbols',
            '/convert': 'POST - Convert currency',
            '/conversions': 'GET - Get conversion history',
            '/cache/status': 'GET - Get cache status',
            '/api/usage': 'GET - Get API usage stats'
        }
    })

@app.route('/symbols', methods=['GET'])
def get_symbols():
    start_time = datetime.now()
    try:
        # Try to get symbols from API first (separate from rates cache)
        response = requests.get(
            f'http://data.fixer.io/api/symbols?access_key={FIXER_API_KEY}',
            timeout=10
        )
        
        response_time = (datetime.now() - start_time).microseconds // 1000
        
        if response.status_code == 200:
            data = response.json()
            if data.get('success'):
                symbols = data.get('symbols', {})
                log_api_usage('symbols_api', True, response_time)
                return jsonify(symbols)
            else:
                log_api_usage('symbols_api', False, response_time)
                print(f"Symbols API error: {data.get('error', {}).get('info', 'Unknown error')}")
        
        # If API fails, get from cached rates or fallback
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor(dictionary=True)
            cursor.execute("""
                SELECT rates FROM exchange_rates 
                WHERE base_currency = 'EUR' 
                ORDER BY last_updated DESC LIMIT 1
            """)
            
            cached = cursor.fetchone()
            cursor.close()
            conn.close()
            
            if cached:
                rates = json.loads(cached['rates'])
                # Create symbols from rates keys
                symbols = {code: code for code in rates.keys()}
                
                # Add common currency names
                common_names = {
                    "USD": "United States Dollar",
                    "EUR": "Euro",
                    "GBP": "British Pound Sterling",
                    "JPY": "Japanese Yen",
                    "INR": "Indian Rupee",
                    "AUD": "Australian Dollar",
                    "CAD": "Canadian Dollar",
                    "CHF": "Swiss Franc",
                    "CNY": "Chinese Yuan",
                    "SGD": "Singapore Dollar",
                }
                
                # Update symbols with proper names where available
                for code in symbols:
                    if code in common_names:
                        symbols[code] = common_names[code]
                
                log_api_usage('symbols_cache', True)
                return jsonify(symbols)
        
        # Fallback to sample symbols
        sample_symbols = {
            "USD": "United States Dollar",
            "EUR": "Euro",
            "GBP": "British Pound Sterling",
            "JPY": "Japanese Yen",
            "AUD": "Australian Dollar",
            "CAD": "Canadian Dollar",
            "CHF": "Swiss Franc",
            "CNY": "Chinese Yuan",
            "INR": "Indian Rupee",
            "SGD": "Singapore Dollar",
        }
        log_api_usage('symbols_fallback', True)
        return jsonify(sample_symbols)
        
    except Exception as e:
        print(f"Error in /symbols: {str(e)}")
        log_api_usage('symbols', False)
        return jsonify({'error': str(e)}), 500

@app.route('/convert', methods=['POST'])
def convert():
    start_time = datetime.now()
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': 'No data provided'}), 400
            
        amount = float(data.get('amount', 0))
        from_currency = data.get('from', 'USD').upper()
        to_currency = data.get('to', 'INR').upper()
        
        if amount <= 0:
            return jsonify({'error': 'Amount must be positive'}), 400
        
        # Get rates (will use cache if available)
        rates = get_exchange_rates('EUR')  # Fixer API uses EUR as base
        
        if not rates:
            return jsonify({'error': 'Unable to fetch exchange rates'}), 500
        
        # Check if both currencies are in rates
        if from_currency not in rates or to_currency not in rates:
            return jsonify({'error': f'Invalid currency code. Available: {list(rates.keys())[:10]}...'}), 400
        
        # Convert via EUR (Fixer base currency is EUR)
        # Convert from_currency to EUR
        amount_in_eur = amount / rates[from_currency]
        
        # Convert EUR to to_currency
        result = amount_in_eur * rates[to_currency]
        
        # Calculate the actual conversion rate
        rate = result / amount
        
        # Log conversion to database
        log_conversion(amount, from_currency, to_currency, rate, result)
        
        response_time = (datetime.now() - start_time).microseconds // 1000
        log_api_usage('convert', True, response_time)
        
        return jsonify({
            'result': round(result, 4),
            'rate': round(rate, 6),
            'from': from_currency,
            'to': to_currency,
            'amount': amount,
            'timestamp': datetime.now().isoformat()
        })
        
    except ValueError:
        log_api_usage('convert', False)
        return jsonify({'error': 'Invalid amount'}), 400
    except Exception as e:
        print(f"Error in /convert: {str(e)}")
        log_api_usage('convert', False)
        return jsonify({'error': str(e)}), 500

def log_conversion(amount, from_currency, to_currency, rate, result):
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

@app.route('/conversions', methods=['GET'])
def get_conversions():
    try:
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
            
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT id, amount, from_currency, to_currency, rate, result,
                   DATE_FORMAT(created_at, '%Y-%m-%d %H:%i:%s') as created_at
            FROM conversions 
            ORDER BY created_at DESC 
            LIMIT 20
        """)
        conversions = cursor.fetchall()
        cursor.close()
        conn.close()
        
        log_api_usage('conversions', True)
        return jsonify(conversions)
    except Exception as e:
        print(f"Error in /conversions: {str(e)}")
        log_api_usage('conversions', False)
        return jsonify({'error': str(e)}), 500

@app.route('/cache/status', methods=['GET'])
def cache_status():
    try:
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
            
        cursor = conn.cursor(dictionary=True)
        
        # Get cache info
        cursor.execute("""
            SELECT 
                COUNT(*) as total_cached,
                SUM(CASE WHEN last_updated >= %s THEN 1 ELSE 0 END) as fresh_cached,
                MIN(last_updated) as oldest_cache,
                MAX(last_updated) as newest_cache
            FROM exchange_rates
        """, (datetime.now() - timedelta(hours=24),))
        
        cache_info = cursor.fetchone()
        
        # Get total conversions count
        cursor.execute("SELECT COUNT(*) as total_conversions FROM conversions")
        total_conversions = cursor.fetchone()['total_conversions']
        
        # Calculate cache age in hours
        if cache_info['newest_cache']:
            cache_age = (datetime.now() - cache_info['newest_cache']).total_seconds() / 3600
        else:
            cache_age = None
        
        cursor.close()
        conn.close()
        
        log_api_usage('cache_status', True)
        
        return jsonify({
            'cache': cache_info,
            'total_conversions': total_conversions,
            'cache_age_hours': round(cache_age, 2) if cache_age else None,
            'cache_valid': cache_info['fresh_cached'] > 0,
            'next_update_in': f"{24 - (cache_age or 0):.1f} hours" if cache_age else "N/A",
            'message': 'Cache valid for 24 hours from last update'
        })
    except Exception as e:
        print(f"Error in /cache/status: {str(e)}")
        log_api_usage('cache_status', False)
        return jsonify({'error': str(e)}), 500

@app.route('/api/usage', methods=['GET'])
def api_usage():
    """Get API usage statistics"""
    try:
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
            
        cursor = conn.cursor(dictionary=True)
        
        # Get today's usage
        cursor.execute("""
            SELECT 
                COUNT(*) as calls_today,
                SUM(CASE WHEN success THEN 1 ELSE 0 END) as success_today,
                SUM(CASE WHEN NOT success THEN 1 ELSE 0 END) as failed_today
            FROM api_usage 
            WHERE DATE(call_time) = CURDATE()
        """)
        today = cursor.fetchone()
        
        # Get last 7 days usage
        cursor.execute("""
            SELECT 
                DATE(call_time) as date,
                COUNT(*) as total_calls,
                SUM(CASE WHEN success THEN 1 ELSE 0 END) as successful_calls
            FROM api_usage 
            WHERE call_time >= DATE_SUB(NOW(), INTERVAL 7 DAY)
            GROUP BY DATE(call_time)
            ORDER BY date DESC
        """)
        last_7_days = cursor.fetchall()
        
        # Get endpoint usage
        cursor.execute("""
            SELECT 
                endpoint,
                COUNT(*) as total_calls,
                AVG(response_time_ms) as avg_response_time
            FROM api_usage 
            WHERE call_time >= DATE_SUB(NOW(), INTERVAL 7 DAY)
            GROUP BY endpoint
            ORDER BY total_calls DESC
        """)
        endpoint_stats = cursor.fetchall()
        
        cursor.close()
        conn.close()
        
        return jsonify({
            'today': today,
            'last_7_days': last_7_days,
            'endpoint_stats': endpoint_stats,
            'api_limit': 100,
            'remaining_calls': max(0, 100 - (today['calls_today'] or 0))
        })
    except Exception as e:
        print(f"Error in /api/usage: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/cache/refresh', methods=['POST'])
def refresh_cache():
    """Force refresh cache (use sparingly to save API calls)"""
    try:
        # Force refresh by marking cache as expired
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor()
            
            # Set last_updated to 25 hours ago to force refresh
            expired_time = datetime.now() - timedelta(hours=25)
            cursor.execute("""
                UPDATE exchange_rates 
                SET last_updated = %s 
                WHERE base_currency = 'EUR'
            """, (expired_time,))
            
            conn.commit()
            cursor.close()
            conn.close()
            
            log_api_usage('cache_refresh', True)
            
            return jsonify({
                'message': 'Cache marked for refresh',
                'next_request': 'Next conversion request will fetch fresh rates from API'
            })
    except Exception as e:
        log_api_usage('cache_refresh', False)
        return jsonify({'error': str(e)}), 500

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    try:
        # Check database connection
        conn = get_db_connection()
        db_ok = conn and conn.is_connected()
        if conn:
            conn.close()
        
        # Check cache status
        cache_status = get_exchange_rates('EUR') is not None
        
        return jsonify({
            'status': 'healthy',
            'timestamp': datetime.now().isoformat(),
            'database': 'connected' if db_ok else 'disconnected',
            'cache': 'available' if cache_status else 'unavailable',
            'api_key': 'configured' if FIXER_API_KEY else 'missing'
        })
    except Exception as e:
        return jsonify({
            'status': 'unhealthy',
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }), 500

if __name__ == '__main__':
    port = int(os.getenv('FLASK_RUN_PORT', 5000))
    host = os.getenv('FLASK_RUN_HOST', '0.0.0.0')
    print(f"🚀 Starting Currency Converter API with Caching on {host}:{port}")
    print(f"📊 Database: {MYSQL_DB}@{MYSQL_HOST}:{MYSQL_PORT}")
    print(f"🔑 Fixer API: {'Configured' if FIXER_API_KEY else 'NOT CONFIGURED'}")
    print(f"💾 Cache duration: 24 hours")
    print(f"📈 API limit: 100 calls/day")
    print("=" * 50)
    app.run(host=host, port=port, debug=True)