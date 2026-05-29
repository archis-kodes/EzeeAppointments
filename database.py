import sqlite3
import random
import string
import os
from datetime import datetime

# =============================================================
# DATABASE PATH — resolved relative to THIS file so the server
# can be launched from any working directory without losing the DB.
# =============================================================

DB_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ezeeappointments.db")


# =============================================================
# DATABASE SETUP
# =============================================================

def init_db():
    """
    Creates the database and all tables.
    Called once when the app starts. Safe to call multiple times.
    """
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()

    # Main appointments table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS appointments (
            id          TEXT PRIMARY KEY,      -- Booking ID like EZE1234
            name        TEXT NOT NULL,         -- Patient's name
            service     TEXT NOT NULL,         -- dental / general / etc.
            day         TEXT NOT NULL,         -- e.g., Monday, Saturday
            time        TEXT NOT NULL,         -- e.g., 10am, 2:30pm
            phone       TEXT NOT NULL,         -- Contact number
            email       TEXT NOT NULL,         -- Patient email (used for OTP & confirmation)
            status      TEXT DEFAULT 'active', -- active / cancelled
            created_at  TEXT NOT NULL          -- When it was booked
        )
    """)

    # Migrate existing DB: add email column if missing
    existing_cols = [row[1] for row in cursor.execute("PRAGMA table_info(appointments)").fetchall()]
    if "email" not in existing_cols:
        cursor.execute("ALTER TABLE appointments ADD COLUMN email TEXT NOT NULL DEFAULT ''")
        print("✅ Migrated: added email column to appointments")

    conn.commit()
    conn.close()


# =============================================================
# GENERATE BOOKING ID
# =============================================================

def generate_booking_id():
    """Returns a unique booking ID like EZE4821."""
    digits = ''.join(random.choices(string.digits, k=4))
    return f"EZE{digits}"


# =============================================================
# SAVE APPOINTMENT
# =============================================================

def save_appointment(name, service, day, time, phone, email=""):
    """
    Saves a confirmed appointment to the database.
    Returns the booking ID so the user can reference it later.
    """
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()

    # Generate a unique ID (retry on collision — extremely unlikely)
    while True:
        booking_id = generate_booking_id()
        cursor.execute("SELECT id FROM appointments WHERE id = ?", (booking_id,))
        if not cursor.fetchone():
            break

    cursor.execute("""
        INSERT INTO appointments (id, name, service, day, time, phone, email, status, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, 'active', ?)
    """, (booking_id, name, service, day, time, phone, email, datetime.now().isoformat()))

    conn.commit()
    conn.close()

    return booking_id


# =============================================================
# GET APPOINTMENT
# =============================================================

def get_appointment(booking_id):
    """
    Fetches appointment details for a given booking ID.
    Returns a formatted string the bot can send to the user.
    """
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()

    cursor.execute(
        "SELECT name, service, day, time, phone, email, status FROM appointments WHERE id = ?",
        (booking_id.upper(),)
    )
    row = cursor.fetchone()
    conn.close()

    if not row:
        return (
            f"❌ No appointment found for ID **{booking_id}**.\n"
            "Please double-check your Booking ID."
        )

    name, service, day, time, phone, email, status = row

    if status == "cancelled":
        return (
            f"⚠️ Booking **{booking_id}** has already been **cancelled**.\n"
            "Would you like to make a new appointment?"
        )

    return (
        f"📋 **Appointment Details**\n\n"
        f"🔖 Booking ID: **{booking_id}**\n"
        f"👤 Name: {name}\n"
        f"🏥 Service: {service.capitalize()}\n"
        f"📅 Day: {day}\n"
        f"⏰ Time: {time}\n"
        f"📞 Phone: {phone}\n"
        f"📧 Email: {email}\n"
        f"✅ Status: Active"
    )


# =============================================================
# CANCEL APPOINTMENT (internal — called after OTP is verified)
# =============================================================

def cancel_appointment(booking_id):
    """
    Cancels an appointment by marking it as 'cancelled'.
    Returns a confirmation or error message.
    """
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()

    cursor.execute(
        "SELECT name, service, day, time, status FROM appointments WHERE id = ?",
        (booking_id.upper(),)
    )
    row = cursor.fetchone()

    if not row:
        conn.close()
        return (
            f"❌ No appointment found for ID **{booking_id}**.\n"
            "Please check your Booking ID and try again."
        )

    name, service, day, time, status = row

    if status == "cancelled":
        conn.close()
        return f"⚠️ Booking **{booking_id}** is already cancelled."

    cursor.execute(
        "UPDATE appointments SET status = 'cancelled' WHERE id = ?",
        (booking_id.upper(),)
    )
    conn.commit()
    conn.close()

    return (
        f"✅ **Appointment Cancelled**\n\n"
        f"Your {service} appointment on {day} at {time} has been cancelled.\n"
        f"We hope to see you again soon, {name}! 😊"
    )
