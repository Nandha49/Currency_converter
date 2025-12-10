# contacts.py - Contact form API routes
from flask import Blueprint, jsonify, request, current_app
import re
from datetime import datetime, timedelta
from database import get_db_connection, log_api_usage
from email_service import email_service

contacts_bp = Blueprint('contacts', __name__, url_prefix='/contact')

def is_valid_email(email):
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

@contacts_bp.route('/submit', methods=['POST'])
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
        
        if len(name) > 100:
            return jsonify({'error': 'Name is too long (max 100 characters)'}), 400
        
        if not email:
            return jsonify({'error': 'Email is required'}), 400
        
        if not is_valid_email(email):
            return jsonify({'error': 'Please enter a valid email address'}), 400
        
        if len(email) > 100:
            return jsonify({'error': 'Email is too long'}), 400
        
        if not message or len(message) < 10:
            return jsonify({'error': 'Message must be at least 10 characters'}), 400
        
        if len(message) > 2000:
            return jsonify({'error': 'Message is too long (max 2000 characters)'}), 400
        
        # Check for spam (rate limiting)
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
        
        cursor = conn.cursor(dictionary=True)
        
        # Check if same email submitted recently
        cursor.execute("""
            SELECT COUNT(*) as count 
            FROM contacts 
            WHERE email = %s AND created_at >= DATE_SUB(NOW(), INTERVAL 1 HOUR)
        """, (email,))
        
        recent_submissions = cursor.fetchone()['count']
        if recent_submissions > 2:
            cursor.close()
            conn.close()
            return jsonify({'error': 'Too many submissions. Please try again later.'}), 429
        
        # Save to database
        insert_query = """
            INSERT INTO contacts (name, email, message, status)
            VALUES (%s, %s, %s, 'new')
        """
        
        cursor.execute(insert_query, (name, email, message))
        contact_id = cursor.lastrowid
        
        conn.commit()
        cursor.close()
        conn.close()
        
        print(f"✅ Contact form submitted - ID: {contact_id}, Name: {name}, Email: {email}")
        
        # Send email notification
        email_service.send_contact_notification(name, email, message)
        
        log_api_usage('contact_submit', True)
        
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