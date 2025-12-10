# routes.py - Main API routes using Blueprint
from flask import Blueprint, jsonify, request, current_app
import requests
import re
import json
from datetime import datetime, timedelta
from database import get_db_connection, log_conversion, log_api_usage
from cache import get_exchange_rates
from email_service import email_service

# Create a blueprint for API routes
api_bp = Blueprint('api', __name__)

# Root endpoint
@api_bp.route('/')
def index():
    return jsonify({
        'message': 'Currency Converter API',
        'status': 'running',
        'cache_enabled': True,
        'api_limit': '100 calls/day',
        'endpoints': {
            '/': 'GET - API info',
            '/symbols': 'GET - Get currency symbols',
            '/convert': 'POST - Convert currency',
            '/conversions': 'GET - Get conversion history',
            '/contact/submit': 'POST - Submit contact form',
            '/cache/status': 'GET - Get cache status',
            '/api/usage': 'GET - Get API usage stats',
            '/health': 'GET - Health check'
        }
    })

@api_bp.route('/symbols', methods=['GET'])
def get_symbols():
    start_time = datetime.now()
    try:
        # Try to get symbols from API
        response = requests.get(
            f'http://data.fixer.io/api/symbols?access_key={current_app.config["FIXER_API_KEY"]}',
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
        
        # Fallback to cached rates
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
                symbols = {code: code for code in rates.keys()}
                
                common_names = {
                    "USD": "United States Dollar",
                    "EUR": "Euro",
                    "GBP": "British Pound Sterling",
                    "JPY": "Japanese Yen",
                    "INR": "Indian Rupee",
                }
                
                for code in symbols:
                    if code in common_names:
                        symbols[code] = common_names[code]
                
                log_api_usage('symbols_cache', True)
                return jsonify(symbols)
        
        # Final fallback
        sample_symbols = {
            "USD": "United States Dollar",
            "EUR": "Euro",
            "GBP": "British Pound Sterling",
            "JPY": "Japanese Yen",
            "INR": "Indian Rupee",
        }
        log_api_usage('symbols_fallback', True)
        return jsonify(sample_symbols)
        
    except Exception as e:
        print(f"Error in /symbols: {str(e)}")
        log_api_usage('symbols', False)
        return jsonify({'error': str(e)}), 500

@api_bp.route('/convert', methods=['POST'])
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
        
        rates = get_exchange_rates('EUR')
        
        if not rates:
            return jsonify({'error': 'Unable to fetch exchange rates'}), 500
        
        if from_currency not in rates or to_currency not in rates:
            return jsonify({'error': f'Invalid currency code'}), 400
        
        amount_in_eur = amount / rates[from_currency]
        result = amount_in_eur * rates[to_currency]
        rate = result / amount
        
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

@api_bp.route('/conversions', methods=['GET'])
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

@api_bp.route('/cache/status', methods=['GET'])
def cache_status():
    try:
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
            
        cursor = conn.cursor(dictionary=True)
        
        cursor.execute("""
            SELECT 
                COUNT(*) as total_cached,
                SUM(CASE WHEN last_updated >= %s THEN 1 ELSE 0 END) as fresh_cached,
                MIN(last_updated) as oldest_cache,
                MAX(last_updated) as newest_cache
            FROM exchange_rates
        """, (datetime.now() - timedelta(hours=24),))
        
        cache_info = cursor.fetchone()
        
        cursor.execute("SELECT COUNT(*) as total_conversions FROM conversions")
        total_conversions = cursor.fetchone()['total_conversions']
        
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
        })
    except Exception as e:
        print(f"Error in /cache/status: {str(e)}")
        log_api_usage('cache_status', False)
        return jsonify({'error': str(e)}), 500

@api_bp.route('/api/usage', methods=['GET'])
def api_usage():
    try:
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
            
        cursor = conn.cursor(dictionary=True)
        
        cursor.execute("""
            SELECT 
                COUNT(*) as calls_today,
                SUM(CASE WHEN success THEN 1 ELSE 0 END) as success_today,
                SUM(CASE WHEN NOT success THEN 1 ELSE 0 END) as failed_today
            FROM api_usage 
            WHERE DATE(call_time) = CURDATE()
        """)
        today = cursor.fetchone()
        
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
        
        cursor.close()
        conn.close()
        
        return jsonify({
            'today': today,
            'last_7_days': last_7_days,
            'api_limit': 100,
            'remaining_calls': max(0, 100 - (today['calls_today'] or 0))
        })
    except Exception as e:
        print(f"Error in /api/usage: {str(e)}")
        return jsonify({'error': str(e)}), 500

@api_bp.route('/health', methods=['GET'])
def health_check():
    try:
        conn = get_db_connection()
        db_ok = conn and conn.is_connected()
        if conn:
            conn.close()
        
        cache_ok = get_exchange_rates('EUR') is not None
        
        return jsonify({
            'status': 'healthy',
            'timestamp': datetime.now().isoformat(),
            'database': 'connected' if db_ok else 'disconnected',
            'cache': 'available' if cache_ok else 'unavailable',
            'api_key': 'configured' if current_app.config['FIXER_API_KEY'] else 'missing',
            'email_service': 'enabled' if email_service.enabled else 'disabled'
        })
    except Exception as e:
        return jsonify({
            'status': 'unhealthy',
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }), 500

# Add contact route if not in separate blueprint
@api_bp.route('/contact/submit', methods=['POST'])
def contact_submit():
    try:
        data = request.get_json()
        name = data.get('name', '').strip()
        email = data.get('email', '').strip()
        message = data.get('message', '').strip()
        
        # Validate input
        if not name or not email or not message:
            return jsonify({'error': 'All fields are required'}), 400
        
        if not re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', email):
            return jsonify({'error': 'Invalid email address'}), 400
        
        # Save to database
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO contacts (name, email, message) 
                VALUES (%s, %s, %s)
            """, (name, email, message))
            conn.commit()
            cursor.close()
            conn.close()
        
        # Send email if service is enabled
        if email_service.enabled:
            email_service.send_contact_notification(name, email, message)
        
        log_api_usage('contact_submit', True)
        return jsonify({
            'message': 'Contact form submitted successfully',
            'email_sent': email_service.enabled
        })
        
    except Exception as e:
        print(f"Error in /contact/submit: {str(e)}")
        log_api_usage('contact_submit', False)
        return jsonify({'error': str(e)}), 500