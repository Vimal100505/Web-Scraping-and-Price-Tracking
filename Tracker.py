"""
Web Scraper and Price Tracker
Monitors product prices and sends email alerts when price drops below target
"""

import requests
from bs4 import BeautifulSoup
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import time
import os
from dotenv import load_dotenv
from datetime import datetime
import re

load_dotenv()


def scrape_price(url, css_selector='.price'):
    """
    Scrapes the price from a given URL using BeautifulSoup
    
    Args:
        url (str): The product URL to scrape
        css_selector (str): CSS selector for the price element (default: '.price')
    
    Returns:
        float: The price as a float, or None if scraping fails
    """
    try:
        # Add headers to mimic a real browser request
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
        }
        
        # Send GET request
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()  # Raise exception for bad status codes
        
        # Parse HTML content
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Find the price element using CSS selector
        price_element = soup.select_one(css_selector)
        
        if price_element is None:
            print(f"Warning: Could not find element with selector '{css_selector}'")
            return None
        
        # Extract text and clean it
        price_text = price_element.get_text(strip=True)
        
        # Remove currency symbols and commas, extract numbers
        # This regex finds patterns like ₹99.99, £1,234.56, etc.
        price_match = re.search(r'[\d,]+\.?\d*', price_text.replace(',', ''))
        
        if price_match:
            price = float(price_match.group())
            print(f"Successfully scraped price: ₹{price:.2f}")
            return price
        else:
            print(f"Warning: Could not extract price from text: '{price_text}'")
            return None
            
    except requests.exceptions.RequestException as e:
        print(f"Error: Network request failed - {e}")
        return None
    except Exception as e:
        print(f"Error: Unexpected error during scraping - {e}")
        return None


def check_price_and_alert(current_price, target_price, product_url, product_name="Product"):
    """
    Compares current price to target price and triggers email if price is lower
    
    Args:
        current_price (float): The current price of the product
        target_price (float): The target price threshold
        product_url (str): URL of the product
        product_name (str): Name of the product for the email
    
    Returns:
        bool: True if alert was sent, False otherwise
    """
    if current_price is None:
        print("Cannot check price - scraping failed")
        return False
    
    print(f"Current price: ₹{current_price:.2f} | Target price: ₹{target_price:.2f}")
    
    if current_price <= target_price:
        print(f"🎉 Price dropped! Sending alert...")
        send_email_alert(current_price, target_price, product_url, product_name)
        return True
    else:
        print(f"Price is still above target. Difference: ₹{current_price - target_price:.2f}")
        return False


def send_email_alert(current_price, target_price, product_url, product_name):
    """
    Sends an email alert when price drops below target
    
    Args:
        current_price (float): The current price
        target_price (float): The target price
        product_url (str): URL of the product
        product_name (str): Name of the product
    """
    try:
        # Get email credentials from environment variables
        sender_email = os.getenv('SENDER_EMAIL')
        sender_password = os.getenv('SENDER_PASSWORD')
        receiver_email = os.getenv('RECEIVER_EMAIL')
        smtp_server = os.getenv('SMTP_SERVER', 'smtp.gmail.com')  # Default to Gmail
        smtp_port = int(os.getenv('SMTP_PORT', '587'))  # Default to TLS port
        
        # Validate environment variables
        if not all([sender_email, sender_password, receiver_email]):
            raise ValueError("Missing email configuration. Please set SENDER_EMAIL, SENDER_PASSWORD, and RECEIVER_EMAIL environment variables.")
        
        # Create message
        message = MIMEMultipart('alternative')
        message['Subject'] = f'🔔 Price Alert: {product_name} - Now ₹{current_price:.2f}!'
        message['From'] = sender_email
        message['To'] = receiver_email
        
        # Email body (both plain text and HTML versions)
        text_body = f"""
Price Alert!

{product_name} has dropped to ₹{current_price:.2f}!
Your target price was: ₹{target_price:.2f}
You save: ₹{target_price - current_price:.2f}

Product URL: {product_url}

Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
        """
        
        html_body = f"""
<html>
  <body style="font-family: Arial, sans-serif; padding: 20px;">
    <h2 style="color: #28a745;">🎉 Price Alert!</h2>
    <p><strong>{product_name}</strong> has dropped in price!</p>
    
    <div style="background-color: #f8f9fa; padding: 15px; border-radius: 5px; margin: 20px 0;">
      <p style="font-size: 18px; margin: 5px 0;">
        <strong>Current Price:</strong> 
        <span style="color: #28a745; font-size: 24px;">₹{current_price:.2f}</span>
      </p>
      <p style="font-size: 14px; margin: 5px 0;">
        <strong>Your Target:</strong> ₹{target_price:.2f}
      </p>
      <p style="font-size: 14px; margin: 5px 0; color: #28a745;">
        <strong>You Save:</strong> ₹{target_price - current_price:.2f}
      </p>
    </div>
    
    <p>
      <a href="{product_url}" 
         style="background-color: #007bff; color: white; padding: 12px 24px; 
                text-decoration: none; border-radius: 5px; display: inline-block;">
        View Product
      </a>
    </p>
    
    <p style="color: #6c757d; font-size: 12px; margin-top: 30px;">
      Alert sent at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
    </p>
  </body>
</html>
        """
        
        # Attach both versions
        part1 = MIMEText(text_body, 'plain')
        part2 = MIMEText(html_body, 'html')
        message.attach(part1)
        message.attach(part2)
        
        # Send email
        with smtplib.SMTP(smtp_server, smtp_port) as server:
            server.starttls()  # Secure the connection
            server.login(sender_email, sender_password)
            server.send_message(message)
        
        print(f"✅ Email alert sent successfully to {receiver_email}")
        
    except ValueError as e:
        print(f"❌ Configuration Error: {e}")
    except smtplib.SMTPAuthenticationError:
        print("❌ Email Error: Authentication failed. Check your email credentials.")
    except smtplib.SMTPException as e:
        print(f"❌ Email Error: Failed to send email - {e}")
    except Exception as e:
        print(f"❌ Unexpected Error: {e}")


def main():
    """
    Main function to run the price tracker
    """
    print("=" * 60)
    print("🛒 Web Scraper and Price Tracker Started")
    print("=" * 60)
    
    # Configuration - Update these values
    PRODUCT_URL = os.getenv('PRODUCT_URL', 'https://example.com/product')
    CSS_SELECTOR = os.getenv('CSS_SELECTOR', '.price')  # Update with actual selector
    TARGET_PRICE = float(os.getenv('TARGET_PRICE', '100.00'))
    PRODUCT_NAME = os.getenv('PRODUCT_NAME', 'Product')
    CHECK_INTERVAL = int(os.getenv('CHECK_INTERVAL', '86400'))  # 24 hours in seconds
    
    print(f"\n📋 Configuration:")
    print(f"   Product: {PRODUCT_NAME}")
    print(f"   URL: {PRODUCT_URL}")
    print(f"   CSS Selector: {CSS_SELECTOR}")
    print(f"   Target Price: ₹{TARGET_PRICE:.2f}")
    print(f"   Check Interval: {CHECK_INTERVAL / 3600:.1f} hours")
    print("=" * 60)
    
    # Continuous monitoring loop
    while True:
        try:
            print(f"\n⏰ Checking price at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            
            # Scrape current price
            current_price = scrape_price(PRODUCT_URL, CSS_SELECTOR)
            
            # Check if price dropped and send alert if needed
            if current_price is not None:
                check_price_and_alert(current_price, TARGET_PRICE, PRODUCT_URL, PRODUCT_NAME)
            
            # Wait before next check
            print(f"\n💤 Sleeping for {CHECK_INTERVAL / 3600:.1f} hours...")
            print(f"   Next check at: {datetime.fromtimestamp(time.time() + CHECK_INTERVAL).strftime('%Y-%m-%d %H:%M:%S')}")
            print("-" * 60)
            
            time.sleep(CHECK_INTERVAL)
            
        except KeyboardInterrupt:
            print("\n\n🛑 Price tracker stopped by user")
            break
        except Exception as e:
            print(f"\n❌ Unexpected error in main loop: {e}")
            print(f"⏳ Waiting 1 hour before retry...")
            time.sleep(3600)  # Wait 1 hour before retrying on error


if __name__ == "__main__":
    # Verify environment variables are set
    required_vars = ['SENDER_EMAIL', 'SENDER_PASSWORD', 'RECEIVER_EMAIL']
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    
    if missing_vars:
        print("⚠️  WARNING: Missing required environment variables:")
        for var in missing_vars:
            print(f"   - {var}")
        print("\nPlease set these variables before running the tracker.")
        print("Example:")
        print("   export SENDER_EMAIL='your_email@gmail.com'")
        print("   export SENDER_PASSWORD='your_app_password'")
        print("   export RECEIVER_EMAIL='recipient@example.com'")
        print("\nOptional variables:")
        print("   - PRODUCT_URL (default: https://example.com/product)")
        print("   - CSS_SELECTOR (default: .price)")
        print("   - TARGET_PRICE (default: 100.00)")
        print("   - PRODUCT_NAME (default: Product)")
        print("   - CHECK_INTERVAL (default: 86400 seconds / 24 hours)")
        print("   - SMTP_SERVER (default: smtp.gmail.com)")
        print("   - SMTP_PORT (default: 587)")
    else:
        main()
        
        