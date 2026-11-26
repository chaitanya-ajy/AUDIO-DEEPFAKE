"""SMTP-based email service for verification, password reset, and notifications.

Handles sending transactional emails with HTML and plain-text fallbacks.
"""

import logging
import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional

from config import Config

logger = logging.getLogger(__name__)


def _send_email(
    to: str,
    subject: str,
    html_body: str,
    text_body: Optional[str] = None,
) -> bool:
    """Low-level email sender via SMTP."""
    if not all([Config.SMTP_HOST, Config.SMTP_USER, Config.SMTP_PASSWORD]):
        logger.warning(
            "SMTP not configured - would send email to %s: %s",
            to,
            subject,
        )
        return False

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = Config.SMTP_FROM
        msg["To"] = to

        if text_body:
            msg.attach(MIMEText(text_body, "plain"))
        msg.attach(MIMEText(html_body, "html"))

        with smtplib.SMTP(Config.SMTP_HOST, Config.SMTP_PORT) as server:
            if Config.SMTP_USE_TLS:
                server.starttls()
            server.login(Config.SMTP_USER, Config.SMTP_PASSWORD)
            server.send_message(msg)

        logger.info("Email sent successfully to %s", to)
        return True
    except Exception as exc:  # noqa: BLE001
        logger.exception("Failed to send email to %s: %s", to, exc)
        return False


def send_verification_email(to: str, token: str, user_name: str) -> bool:
    """Send account verification email."""
    verify_url = f"{os.environ.get('FRONTEND_URL', 'http://localhost:5173')}/verify-email?token={token}"

    html_body = f"""
    <html>
    <body>
        <h2>Welcome to TRUEVOICE!</h2>
        <p>Hello {user_name},</p>
        <p>Please click the button below to verify your email address:</p>
        <p>
            <a href="{verify_url}" style="
                background-color: #4fe3c1;
                color: #06110d;
                padding: 12px 24px;
                text-decoration: none;
                border-radius: 6px;
                font-weight: bold;
                display: inline-block;
                margin: 16px 0;
            ">Verify My Email</a>
        </p>
        <p>Or copy and paste this link into your browser:</p>
        <p>{verify_url}</p>
        <p>This link expires in {Config.EMAIL_VERIFICATION_EXPIRE_HOURS} hours.</p>
        <p>If you didn't create an account, you can safely ignore this email.</p>
        <hr>
        <p style="font-size: 12px; color: #8b98a1;">
            This is an automated message from TRUEVOICE Audio Deepfake Detector.
        </p>
    </body>
    </html>
    """

    text_body = f"""
    Welcome to TRUEVOICE!

    Hello {user_name},

    Please verify your email address by clicking the link below:
    {verify_url}

    This link expires in {Config.EMAIL_VERIFICATION_EXPIRE_HOURS} hours.

    If you didn't create an account, you can safely ignore this email.
    """

    return _send_email(to, "Verify Your Email - TRUEVOICE", html_body, text_body)


def send_password_reset_email(to: str, token: str, user_name: str) -> bool:
    """Send password reset email."""
    reset_url = f"{os.environ.get('FRONTEND_URL', 'http://localhost:5173')}/reset-password?token={token}"

    html_body = f"""
    <html>
    <body>
        <h2>Password Reset Request</h2>
        <p>Hello {user_name},</p>
        <p>We received a request to reset your password. Click the button below to set a new password:</p>
        <p>
            <a href="{reset_url}" style="
                background-color: #ff6b5e;
                color: white;
                padding: 12px 24px;
                text-decoration: none;
                border-radius: 6px;
                font-weight: bold;
                display: inline-block;
                margin: 16px 0;
            ">Reset My Password</a>
        </p>
        <p>Or copy and paste this link into your browser:</p>
        <p>{reset_url}</p>
        <p>This link expires in {Config.PASSWORD_RESET_EXPIRE_HOURS} hours.</p>
        <p>If you didn't request a password reset, please ignore this email.</p>
        <hr>
        <p style="font-size: 12px; color: #8b98a1;">
            This is an automated message from TRUEVOICE Audio Deepfake Detector.
        </p>
    </body>
    </html>
    """

    text_body = f"""
    Password Reset Request

    Hello {user_name},

    We received a request to reset your password. Please click the link below to set a new password:
    {reset_url}

    This link expires in {Config.PASSWORD_RESET_EXPIRE_HOURS} hours.

    If you didn't request a password reset, please ignore this email.
    """

    return _send_email(to, "Password Reset - TRUEVOICE", html_body, text_body)


def send_welcome_email(to: str, user_name: str) -> bool:
    """Send welcome email after account creation."""
    dashboard_url = f"{os.environ.get('FRONTEND_URL', 'http://localhost:5173')}/dashboard"

    html_body = f"""
    <html>
    <body>
        <h2>Welcome to TRUEVOICE!</h2>
        <p>Hello {user_name},</p>
        <p>Thank you for creating an account. You can now:</p>
        <ul>
            <li>Upload and analyze audio files for deepfake detection</li>
            <li>View your detection history</li>
            <li>Generate detailed reports</li>
            <li>Collaborate with team members</li>
        </ul>
        <p>
            <a href="{dashboard_url}" style="
                background-color: #4fe3c1;
                color: #06110d;
                padding: 12px 24px;
                text-decoration: none;
                border-radius: 6px;
                font-weight: bold;
                display: inline-block;
                margin: 16px 0;
            ">Go to Dashboard</a>
        </p>
        <p>Need help? Visit our <a href="{os.environ.get('FRONTEND_URL', 'http://localhost:5173')}/model-card">model card</a> to learn how our detection works.</p>
        <hr>
        <p style="font-size: 12px; color: #8b98a1;">
            This is an automated message from TRUEVOICE Audio Deepfake Detector.
        </p>
    </body>
    </html>
    """

    text_body = f"""
    Welcome to TRUEVOICE!

    Hello {user_name},

    Thank you for creating an account. You can now:
    - Upload and analyze audio files for deepfake detection
    - View your detection history
    - Generate detailed reports
    - Collaborate with team members

    Go to your dashboard: {dashboard_url}

    Need help? Visit our model card to learn how our detection works.
    """

    return _send_email(to, "Welcome to TRUEVOICE!", html_body, text_body)


def send_notification_email(
    to: str,
    subject: str,
    message: str,
    user_name: Optional[str] = None,
) -> bool:
    """Send a generic notification email."""
    greeting = f"Hello {user_name}," if user_name else "Hello,"

    html_body = f"""
    <html>
    <body>
        <h2>Notification from TRUEVOICE</h2>
        <p>{greeting}</p>
        <p>{message}</p>
        <hr>
        <p style="font-size: 12px; color: #8b98a1;">
            This is an automated message from TRUEVOICE Audio Deepfake Detector.
        </p>
    </body>
    </html>
    """

    text_body = f"""
    Notification from TRUEVOICE

    {greeting}

    {message}
    """

    return _send_email(to, subject, html_body, text_body)
