# cache.py - Exchange rate caching
import requests
import json
from datetime import datetime, timedelta
from flask import current_app
from database import get_db_connection, log_api_usage

def get_exchange_rates(base_currency='EUR'):
    """Get cached rates or fetch from API"""
    start_time = datetime.now()
    
    try:
        conn = get_db_connection()
        if not conn:
            log_api_usage('get_exchange_rates', False)
            return None
            
        cursor = conn.cursor()
        
        # Check for recent cached rates (within 24 hours)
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
            
            log_api_usage('cache_hit', True, (datetime.now() - start_time).microseconds // 1000)
            return rates
        
        # Fetch fresh rates from API
        print(f"🔄 Fetching fresh rates for {base_currency} from API")
        
        try:
            response = requests.get(
                f'http://data.fixer.io/api/latest?access_key={current_app.config["FIXER_API_KEY"]}',
                timeout=10
            )
            
            response_time = (datetime.now() - start_time).microseconds // 1000
            
            if response.status_code == 200:
                data = response.json()
                if data.get('success'):
                    rates = data.get('rates', {})
                    
                    # Cache the rates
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
        
        # If API fails, use old cached data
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
            
            log_api_usage('cache_fallback', True)
            return rates
            
        cursor.close()
        conn.close()
        return None
        
    except Exception as e:
        print(f"❌ Error in get_exchange_rates: {e}")
        log_api_usage('get_exchange_rates', False)
        return None