# # app.py - Main Flask application
# from flask import Flask
# from flask_cors import CORS
# import os
# from dotenv import load_dotenv
# from datetime import datetime
# from email_service import email_service  # Add this import

# load_dotenv()

# app = Flask(__name__)
# CORS(app)

# # Configuration
# app.config.update(
#     SECRET_KEY=os.getenv('SECRET_KEY', 'dev-secret-key'),
#     FIXER_API_KEY=os.getenv('FIXER_API_KEY'),
#     MYSQL_HOST=os.getenv('MYSQL_HOST', 'localhost'),
#     MYSQL_USER=os.getenv('MYSQL_USER', 'root'),
#     MYSQL_PASSWORD=os.getenv('MYSQL_PASSWORD', ''),
#     MYSQL_DB=os.getenv('MYSQL_DB', 'currency_converter'),
#     MYSQL_PORT=os.getenv('MYSQL_PORT', 3306),
#     SMTP_SERVER=os.getenv('SMTP_SERVER', 'smtp.gmail.com'),
#     SMTP_PORT=os.getenv('SMTP_PORT', 587),
#     SMTP_USERNAME=os.getenv('SMTP_USERNAME'),
#     SMTP_PASSWORD=os.getenv('SMTP_PASSWORD'),
#     ADMIN_EMAIL=os.getenv('ADMIN_EMAIL')
# )

# # Now you can initialize email_service
# email_service.init_app(app)

# # Import and register blueprints
# from contacts import contacts_bp
# app.register_blueprint(contacts_bp)

# # Import database functions
# from database import get_db_connection
# from cache import get_exchange_rates

# # Import routes
# from routes import *

# if __name__ == '__main__':
#     port = int(os.getenv('FLASK_RUN_PORT', 8000))
#     host = os.getenv('FLASK_RUN_HOST', '0.0.0.0')
    
#     print(f"🚀 Starting Currency Converter API on {host}:{port}")
#     print(f"📊 Database: {app.config['MYSQL_DB']}@{app.config['MYSQL_HOST']}:{app.config['MYSQL_PORT']}")
#     print(f"🔑 Fixer API: {'Configured' if app.config['FIXER_API_KEY'] else 'NOT CONFIGURED'}")
    
#     # Check email service status
#     if email_service.enabled:
#         print(f"📧 Email Service: Enabled ({email_service.admin_email})")
#     else:
#         print("📧 Email Service: Disabled (SMTP credentials not configured)")
    
#     print("=" * 50)
    
#     app.run(host=host, port=port, debug=True)





# app.py - Main Flask application
from flask import Flask
from flask_cors import CORS
import os
from dotenv import load_dotenv
from datetime import datetime
from email_service import email_service

load_dotenv()

app = Flask(__name__)
CORS(app)

# Configuration
app.config.update(
    SECRET_KEY=os.getenv('SECRET_KEY', 'dev-secret-key'),
    FIXER_API_KEY=os.getenv('FIXER_API_KEY'),
    MYSQL_HOST=os.getenv('MYSQL_HOST', 'localhost'),
    MYSQL_USER=os.getenv('MYSQL_USER', 'root'),
    MYSQL_PASSWORD=os.getenv('MYSQL_PASSWORD', ''),
    MYSQL_DB=os.getenv('MYSQL_DB', 'currency_converter'),
    MYSQL_PORT=os.getenv('MYSQL_PORT', 3306),
    SMTP_SERVER=os.getenv('SMTP_SERVER', 'smtp.gmail.com'),
    SMTP_PORT=os.getenv('SMTP_PORT', 587),
    SMTP_USERNAME=os.getenv('SMTP_USERNAME'),
    SMTP_PASSWORD=os.getenv('SMTP_PASSWORD'),
    ADMIN_EMAIL=os.getenv('ADMIN_EMAIL')
)

# Initialize email service
email_service.init_app(app)

# Import and register blueprints
from contacts import contacts_bp
app.register_blueprint(contacts_bp)

# Import database functions
from database import get_db_connection
from cache import get_exchange_rates

# Import route functions from routes.py
from routes import index, get_symbols, convert, get_conversions, cache_status, api_usage, health_check

# Register routes with app
app.add_url_rule('/', 'index', index, methods=['GET'])
app.add_url_rule('/symbols', 'get_symbols', get_symbols, methods=['GET'])
app.add_url_rule('/convert', 'convert', convert, methods=['POST'])
app.add_url_rule('/conversions', 'get_conversions', get_conversions, methods=['GET'])
app.add_url_rule('/cache/status', 'cache_status', cache_status, methods=['GET'])
app.add_url_rule('/api/usage', 'api_usage', api_usage, methods=['GET'])
app.add_url_rule('/health', 'health_check', health_check, methods=['GET'])

if __name__ == '__main__':
    port = int(os.getenv('FLASK_RUN_PORT', 8000))
    host = os.getenv('FLASK_RUN_HOST', '0.0.0.0')
    
    print(f"🚀 Starting Currency Converter API on {host}:{port}")
    print(f"📊 Database: {app.config['MYSQL_DB']}@{app.config['MYSQL_HOST']}:{app.config['MYSQL_PORT']}")
    print(f"🔑 Fixer API: {'Configured' if app.config['FIXER_API_KEY'] else 'NOT CONFIGURED'}")
    
    # Check email service status
    if email_service.enabled:
        print(f"📧 Email Service: Enabled ({email_service.admin_email})")
    else:
        print("📧 Email Service: Disabled (SMTP credentials not configured)")
    
    print("=" * 50)
    
    app.run(host=host, port=port, debug=True)