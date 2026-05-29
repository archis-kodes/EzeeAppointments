import os
import smtplib
import random
import string
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import datetime, timedelta

# =============================================================
# CONFIGURATION
# =============================================================

try:
    from config import GOOGLE_CALENDAR_ID, GMAIL_ADDRESS, GMAIL_APP_PASSWORD
except ImportError:
    GMAIL_ADDRESS       = os.environ.get("GMAIL_ADDRESS", "")
    GMAIL_APP_PASSWORD  = os.environ.get("GMAIL_APP_PASSWORD", "")



# =============================================================
# EMAIL INTEGRATION (Gmail SMTP)
# =============================================================

def send_confirmation_email(to_email, name, service, day, time, phone,
                             booking_id="", event_link=""):
    """
    Sends a formatted HTML confirmation email to the patient.
    Includes the unique Booking ID prominently in the email.
    """

    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"✅ Appointment Confirmed — EzeeAppointments ({day} at {time})"
    msg["From"]    = GMAIL_ADDRESS
    msg["To"]      = to_email

    booking_line = f"  Booking ID: {booking_id}\n" if booking_id else ""

    plain_text = f"""
Hi {name},

Your appointment on EzeeAppointments has been confirmed!

Details:
  Booking ID: {booking_id}
  Service : {service.capitalize()}
  Day     : {day}
  Time    : {time}
  Phone   : {phone}

{f"Add to Google Calendar: {event_link}" if event_link else ""}

Keep your Booking ID handy — you'll need it if you want to cancel.

If you need to cancel or reschedule, please reply to this email
or chat with us at our website.

See you soon!
EzeeAppointments Team
    """.strip()

    cal_button = ""
    if event_link:
        cal_button = f"""
        <a href="{event_link}" style="
            display:inline-block; margin-top:16px;
            background:#2e9e6b; color:#fff;
            padding:10px 20px; border-radius:8px;
            text-decoration:none; font-weight:600;
            font-size:14px;">
            📆 Add to Google Calendar
        </a>
        """

    booking_id_row = ""
    if booking_id:
        booking_id_row = f"""
          <div class="row" style="background:#eef7f2;">
            <span class="label">🔖 Booking ID</span>
            <span class="value" style="color:#2e9e6b; font-size:18px; letter-spacing:2px;">{booking_id}</span>
          </div>
        """

    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
      <meta charset="UTF-8"/>
      <style>
        body {{ font-family: 'Helvetica Neue', Arial, sans-serif;
                background:#f0f4f8; margin:0; padding:20px; }}
        .card {{ background:#fff; max-width:520px; margin:0 auto;
                 border-radius:16px; overflow:hidden;
                 box-shadow:0 4px 20px rgba(0,0,0,0.08); }}
        .header {{ background:#1a2e44; padding:32px 28px; text-align:center; }}
        .header h1 {{ color:#fff; margin:0; font-size:22px; }}
        .header p  {{ color:rgba(255,255,255,0.6); margin:6px 0 0; font-size:13px; }}
        .badge {{ display:inline-block; background:#2e9e6b;
                  color:#fff; border-radius:20px; padding:4px 14px;
                  font-size:12px; font-weight:600; margin-top:10px; }}
        .body {{ padding:28px; }}
        .row {{ display:flex; align-items:center;
                padding:10px 0; border-bottom:1px solid #f0f4f8; }}
        .row:last-child {{ border-bottom:none; }}
        .label {{ color:#6b7280; font-size:13px; width:110px; flex-shrink:0; }}
        .value {{ color:#111827; font-size:14px; font-weight:600; }}
        .note {{ margin-top:20px; padding:12px 16px; background:#fff8e1;
                 border-left:4px solid #f59e0b; border-radius:6px;
                 font-size:13px; color:#78350f; }}
        .footer {{ padding:20px 28px; background:#f9fafb;
                   text-align:center; font-size:12px; color:#9ca3af; }}
      </style>
    </head>
    <body>
      <div class="card">

        <div class="header">
          <h1>🗓️ EzeeAppointments</h1>
          <p>Appointment Confirmation</p>
          <div class="badge">✅ Confirmed</div>
        </div>

        <div class="body">
          <p style="font-size:15px; color:#111827; margin:0 0 20px;">
            Hi <strong>{name}</strong>, your appointment is booked! Here are your details:
          </p>

          {booking_id_row}
          <div class="row">
            <span class="label">🏥 Service</span>
            <span class="value">{service.capitalize()}</span>
          </div>
          <div class="row">
            <span class="label">📅 Day</span>
            <span class="value">{day}</span>
          </div>
          <div class="row">
            <span class="label">⏰ Time</span>
            <span class="value">{time}</span>
          </div>
          <div class="row">
            <span class="label">📞 Phone</span>
            <span class="value">{phone}</span>
          </div>

          {cal_button}

          <div class="note">
            💡 <strong>Keep your Booking ID:</strong> <code>{booking_id}</code><br>
            You'll need it if you want to cancel your appointment.
          </div>

          <p style="margin-top:24px; font-size:13px; color:#6b7280;">
            Need to cancel or reschedule? Reply to this email or visit our website.
          </p>
        </div>

        <div class="footer">
          EzeeAppointments · contact@ezeeappointments.com
        </div>

      </div>
    </body>
    </html>
    """

    msg.attach(MIMEText(plain_text, "plain"))
    msg.attach(MIMEText(html, "html"))

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(GMAIL_ADDRESS, GMAIL_APP_PASSWORD)
            server.sendmail(GMAIL_ADDRESS, to_email, msg.as_string())
        print(f"✅ Confirmation email sent to {to_email}")

    except smtplib.SMTPAuthenticationError:
        print("⚠️  Gmail auth failed. Check GMAIL_ADDRESS and GMAIL_APP_PASSWORD in config.py")

    except Exception as e:
        print(f"⚠️  Email send failed: {e}")

def send_cancellation_email(to_email, name, service, day, time, booking_id):
    if not GMAIL_ADDRESS or not GMAIL_APP_PASSWORD:
        print("⚠️  Email credentials not set. Cancellation email skipped.")
        return

    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"EzeeAppointments — Appointment Cancelled ({booking_id})"
    msg["From"]    = GMAIL_ADDRESS
    msg["To"]      = to_email

    plain = f"""
Hi {name},

Your appointment has been successfully cancelled.

Booking ID : {booking_id}
Service    : {service.capitalize()}
Day        : {day}
Time       : {time}

If this was a mistake, please contact us or book a new appointment.

— EzeeAppointments Team
    """.strip()

    html = f"""
    <!DOCTYPE html>
    <html>
    <head><meta charset="UTF-8"/>
    <style>
      body {{ font-family: 'Helvetica Neue', Arial, sans-serif; background:#f0f4f8; margin:0; padding:20px; }}
      .card {{ background:#fff; max-width:480px; margin:0 auto; border-radius:16px; overflow:hidden;
               box-shadow:0 4px 20px rgba(0,0,0,0.08); }}
      .header {{ background:#FF6B6B; padding:28px; text-align:center; }}
      .header h1 {{ color:#fff; margin:0; font-size:20px; }}
      .body {{ padding:28px; }}
      .detail {{ background:#f9fafb; border-radius:10px; padding:16px; margin:16px 0; }}
      .detail p {{ margin:6px 0; font-size:14px; color:#374151; }}
      .footer {{ padding:16px 28px; background:#f9fafb; text-align:center; font-size:12px; color:#9ca3af; }}
    </style>
    </head>
    <body>
      <div class="card">
        <div class="header"><h1>❌ Appointment Cancelled</h1></div>
        <div class="body">
          <p style="font-size:15px; color:#111827;">Hi <strong>{name}</strong>,</p>
          <p style="color:#6b7280; font-size:14px;">Your appointment has been successfully cancelled.</p>
          <div class="detail">
            <p>🔖 <strong>Booking ID:</strong> {booking_id}</p>
            <p>🏥 <strong>Service:</strong> {service.capitalize()}</p>
            <p>📅 <strong>Day:</strong> {day}</p>
            <p>⏰ <strong>Time:</strong> {time}</p>
          </div>
          <p style="color:#6b7280; font-size:13px;">If this was a mistake, please book a new appointment.</p>
        </div>
        <div class="footer">EzeeAppointments · We hope to see you again soon 😊</div>
      </div>
    </body>
    </html>
    """

    msg.attach(MIMEText(plain, "plain"))
    msg.attach(MIMEText(html, "html"))

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(GMAIL_ADDRESS, GMAIL_APP_PASSWORD)
            server.sendmail(GMAIL_ADDRESS, to_email, msg.as_string())
        print(f"✅ Cancellation email sent to {to_email}")
    except Exception as e:
        print(f"⚠️  Cancellation email failed: {e}")
