"""
Simple script to test email sending and debug issues
Run: python manage.py shell < test_email_debug.py
Or: python test_email_debug.py (if Django is set up)
"""
import os
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'zipeline_mcp.settings')
django.setup()

from django.core.mail import send_mail, EmailMultiAlternatives
from django.conf import settings
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_simple_email():
    """Test sending a simple email"""
    print("\n" + "="*80)
    print("TESTING SIMPLE EMAIL")
    print("="*80)
    
    try:
        recipient = input("Enter recipient email: ").strip()
        if not recipient:
            print("No recipient provided")
            return
        
        print(f"\nEmail settings:")
        print(f"  EMAIL_HOST: {settings.EMAIL_HOST}")
        print(f"  EMAIL_PORT: {settings.EMAIL_PORT}")
        print(f"  EMAIL_HOST_USER: {settings.EMAIL_HOST_USER}")
        print(f"  EMAIL_USE_TLS: {settings.EMAIL_USE_TLS}")
        print(f"  DEFAULT_FROM_EMAIL: {settings.DEFAULT_FROM_EMAIL}")
        print(f"\nSending test email to: {recipient}")
        
        send_mail(
            subject="Test Email from Zipeline",
            message="This is a test email to verify email configuration.",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient],
            fail_silently=False,
        )
        
        print("✓ Email sent successfully!")
        print("  Please check your inbox and spam folder.")
        
    except Exception as e:
        print(f"✗ Error sending email: {str(e)}")
        import traceback
        traceback.print_exc()

def test_html_email():
    """Test sending an HTML email"""
    print("\n" + "="*80)
    print("TESTING HTML EMAIL")
    print("="*80)
    
    try:
        recipient = input("Enter recipient email: ").strip()
        if not recipient:
            print("No recipient provided")
            return
        
        html_content = """
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
        </head>
        <body style="font-family: Arial, sans-serif;">
            <h1>Test HTML Email</h1>
            <p>This is a test HTML email to verify HTML email sending works.</p>
        </body>
        </html>
        """
        
        plain_text = "Test HTML Email\n\nThis is a test HTML email to verify HTML email sending works."
        
        print(f"\nSending HTML email to: {recipient}")
        
        email = EmailMultiAlternatives(
            subject="Test HTML Email from Zipeline",
            body=plain_text,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[recipient],
        )
        email.attach_alternative(html_content, "text/html")
        email.send(fail_silently=False)
        
        print("✓ HTML email sent successfully!")
        print("  Please check your inbox and spam folder.")
        
    except Exception as e:
        print(f"✗ Error sending HTML email: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    print("\nEmail Debugging Tool")
    print("="*80)
    print("\nChoose test:")
    print("1. Simple text email")
    print("2. HTML email")
    print("3. Both")
    
    choice = input("\nEnter choice (1/2/3): ").strip()
    
    if choice == "1":
        test_simple_email()
    elif choice == "2":
        test_html_email()
    elif choice == "3":
        test_simple_email()
        test_html_email()
    else:
        print("Invalid choice")

