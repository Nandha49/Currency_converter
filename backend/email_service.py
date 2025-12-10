# email_service.py - Email service
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
import os

class EmailService:
    def __init__(self):
        self._initialized = False
        self.smtp_server = None
        self.smtp_port = None
        self.smtp_username = None
        self.smtp_password = None
        self.admin_email = None
        self.enabled = False
    
    def init_app(self, app):
        if self._initialized:
            return
            
        self.smtp_server = app.config.get('SMTP_SERVER', 'smtp.gmail.com')
        self.smtp_port = app.config.get('SMTP_PORT', 587)
        self.smtp_username = app.config.get('SMTP_USERNAME')
        self.smtp_password = app.config.get('SMTP_PASSWORD')
        self.admin_email = app.config.get('ADMIN_EMAIL')
        self.enabled = all([self.smtp_username, self.smtp_password, self.admin_email])
        self._initialized = True
        
        if not self.enabled:
            print("⚠️ Email service disabled - SMTP credentials not configured")
        else:
            print(f"✅ Email service initialized for {self.admin_email}")
    
    def send_contact_notification(self, name, email, message):
        """Send email notification about new contact submission"""
        if not self._initialized:
            print("❌ Email service not initialized")
            return False
        
        if not self.enabled:
            print("❌ Email service disabled")
            return False
        
        try:
            msg = MIMEMultipart()
            msg['From'] = self.smtp_username
            msg['To'] = self.admin_email
            msg['Subject'] = f'📩 New Contact Form - CurrencyApp'
            
            html = f"""
            <!DOCTYPE html>
            <html>
            <head>
                <style>
                    body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                    .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                    .header {{ background: linear-gradient(90deg, #6a11cb, #2575fc); color: white; padding: 20px; text-align: center; border-radius: 5px 5px 0 0; }}
                    .content {{ background: #f9f9f9; padding: 20px; border: 1px solid #ddd; }}
                    .info-label {{ font-weight: bold; color: #6a11cb; }}
                </style>
            </head>
            <body>
                <div class="container">
                    <div class="header">
                        <h2>New Contact Form Submission</h2>
                        <p>CurrencyApp Contact Form</p>
                    </div>
                    <div class="content">
                        <p><span class="info-label">📅 Time:</span> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
                        <p><span class="info-label">👤 Name:</span> {name}</p>
                        <p><span class="info-label">📧 Email:</span> {email}</p>
                        <p><span class="info-label">💬 Message:</span></p>
                        <p>{message}</p>
                    </div>
                </div>
            </body>
            </html>
            """
            
            msg.attach(MIMEText(html, 'html'))
            
            server = smtplib.SMTP(self.smtp_server, self.smtp_port)
            server.starttls()
            server.login(self.smtp_username, self.smtp_password)
            server.send_message(msg)
            server.quit()
            
            print(f"✅ Contact notification email sent to {self.admin_email}")
            return True
            
        except Exception as e:
            print(f"❌ Failed to send email notification: {e}")
            return False

# Create global instance
email_service = EmailService()