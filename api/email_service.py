"""
Email Service for Insider Threat Dashboard

This module handles email notifications for high-risk users and security alerts.
Uses EmailJS for sending emails without requiring SMTP configuration.
"""

import requests
import json
from typing import Optional
from datetime import datetime

from config import get_settings
from utils import setup_logger

logger = setup_logger(__name__)

class EmailService:
    """Service for sending email notifications"""
    
    def __init__(self):
        self.settings = get_settings()
        self.admin_email = "shaikraiyan2005@gmail.com"
        
        # EmailJS configuration (will be set via environment variables)
        self.emailjs_service_id = getattr(self.settings, 'EMAILJS_SERVICE_ID', None)
        self.emailjs_template_id = getattr(self.settings, 'EMAILJS_TEMPLATE_ID', None)
        self.emailjs_public_key = getattr(self.settings, 'EMAILJS_PUBLIC_KEY', None)
        self.emailjs_private_key = getattr(self.settings, 'EMAILJS_PRIVATE_KEY', None)
    
    def send_high_risk_alert(self, user_email: str, user_name: str, risk_score: float, risk_factors: list) -> bool:
        """
        Send email alert when user risk score exceeds 40
        
        Args:
            user_email: Email of the high-risk user
            user_name: Name of the high-risk user
            risk_score: Current risk score
            risk_factors: List of risk factors
            
        Returns:
            True if email sent successfully, False otherwise
        """
        try:
            # Create email content
            subject = f"🚨 HIGH RISK ALERT: {user_email} (Score: {risk_score:.1f})"
            
            # HTML email body
            html_body = f"""
            <html>
            <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
                <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                    <div style="background: linear-gradient(135deg, #ff6b6b, #ee5a24); color: white; padding: 20px; border-radius: 10px; text-align: center;">
                        <h1 style="margin: 0; font-size: 24px;">🚨 HIGH RISK ALERT</h1>
                        <p style="margin: 10px 0 0 0; font-size: 16px;">Insider Threat Dashboard</p>
                    </div>
                    
                    <div style="background: #f8f9fa; padding: 20px; border-radius: 10px; margin: 20px 0;">
                        <h2 style="color: #e74c3c; margin-top: 0;">User Risk Score Exceeded Threshold</h2>
                        
                        <div style="background: white; padding: 15px; border-radius: 8px; border-left: 4px solid #e74c3c;">
                            <p><strong>User:</strong> {user_name or user_email}</p>
                            <p><strong>Email:</strong> {user_email}</p>
                            <p><strong>Risk Score:</strong> <span style="color: #e74c3c; font-weight: bold; font-size: 18px;">{risk_score:.1f}/50</span></p>
                            <p><strong>Risk Level:</strong> <span style="color: #e74c3c; font-weight: bold;">HIGH</span></p>
                            <p><strong>Alert Time:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
                        </div>
                        
                        <h3 style="color: #2c3e50; margin-top: 25px;">Top Risk Factors:</h3>
                        <ul style="background: white; padding: 15px; border-radius: 8px;">
                            {"".join([f"<li style='margin: 5px 0;'>{factor}</li>" for factor in risk_factors[:5]])}
                        </ul>
                        
                        <h3 style="color: #2c3e50;">Recommended Actions:</h3>
                        <div style="background: #fff3cd; padding: 15px; border-radius: 8px; border-left: 4px solid #ffc107;">
                            <ul style="margin: 0;">
                                <li>Immediately review user's recent activities</li>
                                <li>Monitor all system access closely</li>
                                <li>Consider restricting access to sensitive systems</li>
                                <li>Schedule security interview with user</li>
                                <li>Implement enhanced monitoring protocols</li>
                            </ul>
                        </div>
                        
                        <div style="text-align: center; margin-top: 30px;">
                            <a href="http://localhost:3000/employee-details" 
                               style="background: #3498db; color: white; padding: 12px 24px; text-decoration: none; border-radius: 6px; display: inline-block;">
                                View Employee Details
                            </a>
                        </div>
                    </div>
                    
                    <div style="text-align: center; color: #666; font-size: 12px; margin-top: 20px;">
                        <p>This is an automated alert from the Insider Threat Dashboard</p>
                        <p>Please do not reply to this email</p>
                    </div>
                </div>
            </body>
            </html>
            """
            
            # Plain text version
            text_body = f"""
HIGH RISK ALERT - Insider Threat Dashboard

User: {user_name or user_email}
Email: {user_email}
Risk Score: {risk_score:.1f}/50 (HIGH)
Alert Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

Top Risk Factors:
{chr(10).join([f"- {factor}" for factor in risk_factors[:5]])}

Recommended Actions:
- Immediately review user's recent activities
- Monitor all system access closely
- Consider restricting access to sensitive systems
- Schedule security interview with user
- Implement enhanced monitoring protocols

View Details: http://localhost:3000/employee-details

This is an automated alert from the Insider Threat Dashboard.
            """
            
            # Try to send via EmailJS if configured
            if self._is_emailjs_configured():
                email_sent = self._send_emailjs_email(subject, html_body, user_email, risk_score, risk_factors)
                if email_sent:
                    logger.info(f"✅ HIGH RISK EMAIL ALERT sent via EmailJS to {self.admin_email}")
                else:
                    logger.error(f"❌ Failed to send email via EmailJS")
            else:
                logger.warning(f"EmailJS not configured - email notification logged only")
            
            # Always log for visibility
            logger.warning(f"HIGH RISK ALERT EMAIL for {user_email} (Score: {risk_score:.1f})")
            logger.warning(f"Subject: {subject}")
            
            # Print to console for immediate visibility
            print(f"\n🚨 HIGH RISK ALERT EMAIL NOTIFICATION 🚨")
            print(f"To: {self.admin_email}")
            print(f"Subject: {subject}")
            print(f"User: {user_email} (Risk Score: {risk_score:.1f})")
            print(f"Risk Factors: {', '.join(risk_factors[:3])}...")
            print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            
            if self._is_emailjs_configured():
                print("📧 Email sent via EmailJS")
            else:
                print("⚠️  EmailJS not configured - add EMAILJS_* variables to .env")
            print("=" * 60)
            
            return True
            
        except Exception as e:
            logger.error(f"Error sending high risk alert email: {str(e)}")
            return False
    
    def _is_emailjs_configured(self) -> bool:
        """Check if EmailJS is properly configured"""
        return all([
            self.emailjs_service_id,
            self.emailjs_template_id,
            self.emailjs_public_key,
            self.emailjs_private_key
        ])
    
    def _send_emailjs_email(self, subject: str, html_body: str, user_email: str, risk_score: float, risk_factors: list) -> bool:
        """
        Send email via EmailJS service
        
        Args:
            subject: Email subject
            html_body: HTML email body
            user_email: Email of the high-risk user
            risk_score: Current risk score
            risk_factors: List of risk factors
            
        Returns:
            True if sent successfully, False otherwise
        """
        try:
            # EmailJS API endpoint
            url = "https://api.emailjs.com/api/v1.0/email/send"
            
            # Prepare email data for EmailJS template
            email_data = {
                "service_id": self.emailjs_service_id,
                "template_id": self.emailjs_template_id,
                "user_id": self.emailjs_public_key,
                "accessToken": self.emailjs_private_key,
                "template_params": {
                    "to_email": self.admin_email,
                    "subject": subject,
                    "user_email": user_email,
                    "user_name": user_email.split('@')[0],
                    "risk_score": f"{risk_score:.1f}",
                    "risk_level": "HIGH" if risk_score >= 40 else "MEDIUM",
                    "risk_factors": ", ".join(risk_factors[:5]),
                    "alert_time": datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    "dashboard_url": "http://localhost:3000/employee-details",
                    "message": f"User {user_email} has exceeded the risk threshold with a score of {risk_score:.1f}/50. Immediate attention required."
                }
            }
            
            # Send email via EmailJS
            headers = {
                "Content-Type": "application/json"
            }
            
            response = requests.post(url, data=json.dumps(email_data), headers=headers, timeout=10)
            
            if response.status_code == 200:
                logger.info(f"✅ EmailJS email sent successfully to {self.admin_email}")
                return True
            else:
                logger.error(f"❌ EmailJS API error: {response.status_code} - {response.text}")
                return False
                
        except requests.exceptions.Timeout:
            logger.error("❌ EmailJS request timeout")
            return False
        except Exception as e:
            logger.error(f"❌ Error sending EmailJS email: {str(e)}")
            return False

# Global email service instance
_email_service: Optional[EmailService] = None

def get_email_service() -> EmailService:
    """Get the global email service instance"""
    global _email_service
    if _email_service is None:
        _email_service = EmailService()
    return _email_service