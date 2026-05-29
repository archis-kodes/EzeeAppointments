import re
from datetime import datetime, timedelta
from integrations import send_confirmation_email
from database import save_appointment


# =============================================================
# SECTION 1: INTENT DEFINITIONS
# =============================================================

INTENTS = {
    "book_appointment": [
        "book", "appointment", "schedule", "reserve", "slot",
        "see a doctor", "visit", "consult", "i need a doctor",
        "make an appointment", "set up", "i want to come"
    ],
    "cancel_appointment": [
        "cancel", "cancellation", "remove", "delete my appointment",
        "don't want", "won't be coming", "need to cancel", "call off",
        "cancel my", "cancel appointment", "cancel booking"
    ],
    "check_appointment": [
        "my appointment", "check booking", "what time", "when is my",
        "do i have", "booking details", "my booking"
    ],
    "ask_hours": [
        "hours", "open", "timing", "working hours", "what time do you",
        "when are you", "close", "closing time", "opening"
    ],
    "ask_services": [
        "services", "what do you offer", "treatments", "what can you",
        "specialties", "doctors", "dental", "general", "pediatric",
        "specialist", "what kind", "types of"
    ],
    "ask_cost": [
        "cost", "price", "fee", "how much", "charge", "payment",
        "expensive", "affordable", "rates", "pricing"
    ],
    "ask_insurance": [
        "insurance", "coverage", "medisave", "cashless", "covered",
        "health card", "claim"
    ],
    "greet": [
        "hi", "hello", "hey", "good morning", "good afternoon",
        "good evening", "howdy", "what's up", "sup"
    ],
    "goodbye": [
        "bye", "goodbye", "see you", "thanks", "thank you",
        "that's all", "done", "exit", "quit", "no more"
    ],
    "affirm": [
        "yes", "yeah", "yep", "sure", "correct", "right",
        "confirm", "go ahead", "ok", "okay", "sounds good", "confirmed"
    ],
    "deny": [
        "no", "nope", "nah", "not right", "cancel that",
        "wrong", "incorrect"
    ]
}


# =============================================================
# SECTION 2: INTENT CLASSIFIER
# =============================================================

def classify_intent(user_message):
    message = user_message.lower()
    scores = {}
    for intent, keywords in INTENTS.items():
        score = sum(1 for keyword in keywords if keyword in message)
        if score > 0:
            scores[intent] = score
    if not scores:
        return "unknown"
    return max(scores, key=scores.get)


# =============================================================
# SECTION 3: ENTITY EXTRACTOR
# =============================================================

def extract_entities(user_message):
    message = user_message.lower()
    entities = {}

    time_match = re.search(r'\b(\d{1,2}(?::\d{2})?\s*(?:am|pm)?)\b', message)
    if time_match:
        entities["time"] = time_match.group(1).strip()

    for day in ["monday","tuesday","wednesday","thursday","friday","saturday","sunday"]:
        if day in message:
            entities["day"] = day
            break

    if "today" in message:
        entities["day"] = datetime.now().strftime("%A").lower()
    elif "tomorrow" in message:
        entities["day"] = (datetime.now() + timedelta(days=1)).strftime("%A").lower()

    services = {
        "dental":    ["dental", "dentist", "tooth", "teeth"],
        "general":   ["general", "gp", "checkup", "check-up", "fever", "cold"],
        "pediatric": ["pediatric", "child", "children", "kid", "baby"],
        "specialist":["specialist", "refer"]
    }
    for service, keywords in services.items():
        if any(kw in message for kw in keywords):
            entities["service"] = service
            break

    name_match = re.search(
        r"(?:my name is|i am|i'm|call me)\s+([a-zA-Z]+(?:\s[a-zA-Z]+)?)", message
    )
    if name_match:
        entities["name"] = name_match.group(1).title()

    email_match = re.search(
        r'\b[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}\b', user_message
    )
    if email_match:
        entities["email"] = email_match.group(0).lower()

    phone_match = re.search(r'\b(\+?\d[\d\s\-]{7,14}\d)\b', user_message)
    if phone_match:
        entities["phone"] = phone_match.group(1).strip()

    # Booking ID: EZE1234 or legacy CLN1234
    id_match = re.search(r'\b((EZE|CLN)\d{4})\b', user_message.upper())
    if id_match:
        entities["booking_id"] = id_match.group(1)

    return entities


# =============================================================
# SECTION 4: SESSION MEMORY
# =============================================================

sessions = {}

def get_session(session_id):
    if session_id not in sessions:
        sessions[session_id] = {"flow": None, "step": None, "data": {}}
    return sessions[session_id]

def clear_session(session_id):
    sessions[session_id] = {"flow": None, "step": None, "data": {}}


# =============================================================
# SECTION 5: BOOKING FLOW CONSTANTS
# =============================================================

BOOKING_STEPS = ["service", "name", "email", "day", "time", "phone"]

BOOKING_QUESTIONS = {
    "service": (
        "What type of appointment do you need?\n\n"
        "🦷 *Dental*  |  🩺 *General*  |  👶 *Pediatric*  |  🔬 *Specialist*"
    ),
    "name":    "Got it! What's your **full name**?",
    "email":   "What's your **email address**? We'll send your confirmation there.",
    "day":     "Which **day** works for you? *(e.g., Monday, this Saturday)*",
    "time":    "What **time** would you prefer? *(e.g., 10am, 2:30pm)*",
    "phone":   "Almost done! What's your **phone number**?",
}

FIELD_LABELS = {
    "service": "Service", "name": "Name", "email": "Email",
    "day": "Day", "time": "Time", "phone": "Phone",
}

EDITABLE_FIELDS = {
    "service": ["service", "type", "appointment type"],
    "name":    ["name", "my name"],
    "email":   ["email", "email address", "mail"],
    "day":     ["day", "date", "when"],
    "time":    ["time", "hour", "slot"],
    "phone":   ["phone", "number", "contact", "mobile"],
}


# =============================================================
# SECTION 6: REVIEW SUMMARY BUILDER
# =============================================================

def build_review_message(data):
    icons = {
        "service": "🏥", "name": "👤", "email": "📧",
        "day": "📅", "time": "⏰", "phone": "📞"
    }
    lines = ["📋 **Please review your booking details:**\n"]
    for field in BOOKING_STEPS:
        value = data.get(field, "—")
        if field == "service":
            value = value.capitalize()
        lines.append(f"{icons[field]} **{FIELD_LABELS[field]}:** {value}")

    lines.append(
        "\nType **confirm** to finalize, or tell me what to change.\n"
        "*(e.g., \"change my email\", \"edit time\", \"update name\")*"
    )
    return "\n".join(lines)


# =============================================================
# SECTION 7: FIELD VALIDATOR
# =============================================================

def validate_field(field, raw_value, entities):
    if field == "service":
        service = entities.get("service") or _extract_service_from_text(raw_value)
        if service:
            return True, service
        return False, "Please choose: **Dental**, **General**, **Pediatric**, or **Specialist**."

    elif field == "name":
        name = entities.get("name") or raw_value.strip().title()
        if len(name.strip()) >= 2 and re.search(r'[a-zA-Z]', name):
            return True, name.strip().title()
        return False, "Please enter your **full name** (at least 2 characters)."

    elif field == "email":
        email = entities.get("email")
        if email:
            return True, email
        match = re.search(r'\b[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}\b', raw_value)
        if match:
            return True, match.group(0).lower()
        return False, "Please enter a **valid email address** *(e.g., john@example.com)*."

    elif field == "day":
        day = entities.get("day")
        if day:
            return True, day.capitalize()
        return False, "I didn't catch the day. Try: *Monday*, *Tuesday*, *this Saturday*, etc."

    elif field == "time":
        time = entities.get("time") or _extract_time_from_text(raw_value)
        if time:
            return True, time
        return False, "Please mention a time like **10am** or **2:30pm**."

    elif field == "phone":
        phone = entities.get("phone") or re.sub(r'\D', '', raw_value)
        if len(phone) >= 8:
            return True, phone
        return False, "Please share a valid **phone number** (at least 8 digits)."

    return False, "Unknown field."


# =============================================================
# SECTION 8: EDIT FIELD DETECTOR
# =============================================================

def detect_edit_field(user_message):
    message = user_message.lower()
    for field, keywords in EDITABLE_FIELDS.items():
        if any(kw in message for kw in keywords):
            return field
    return None


# =============================================================
# SECTION 9: BOOKING FLOW HANDLER
# =============================================================

def handle_booking_flow(session_id, user_message, entities):
    session = get_session(session_id)
    data = session["data"]
    step = session["step"]

    # STATE: editing a field
    if step and step.startswith("editing:"):
        field = step.split(":")[1]
        is_valid, result = validate_field(field, user_message, entities)
        if not is_valid:
            return result
        data[field] = result
        session["step"] = "review"
        return (
            f"✅ **{FIELD_LABELS[field]} updated to:** {result}\n\n"
            + build_review_message(data)
        )

    # STATE: review
    if step == "review":
        intent = classify_intent(user_message)
        if intent == "affirm":
            return finalize_booking(session_id, data)
        edit_field = detect_edit_field(user_message)
        if edit_field:
            session["step"] = f"editing:{edit_field}"
            return (
                f"Sure! Let's update your **{FIELD_LABELS[edit_field]}**.\n"
                + BOOKING_QUESTIONS[edit_field]
            )
        return (
            "Please type **confirm** to book, or tell me what to change.\n"
            "*(e.g., \"change email\", \"edit time\", \"update name\")*"
        )

    # STATE: collecting a field
    if step in BOOKING_STEPS:
        is_valid, result = validate_field(step, user_message, entities)
        if not is_valid:
            return result
        data[step] = result

    # Find the NEXT missing field
    for field in BOOKING_STEPS:
        if field not in data:
            session["step"] = field
            return BOOKING_QUESTIONS[field]

    # All fields done → REVIEW
    session["step"] = "review"
    return build_review_message(data)


# =============================================================
# SECTION 10: FINALIZE BOOKING
# =============================================================

def finalize_booking(session_id, data):
    """
    Saves appointment to DB, creates calendar event, sends email.
    The email includes the unique Booking ID.
    """

    # Save to database — get back the unique Booking ID
    booking_id = save_appointment(
        name=data["name"],
        service=data["service"],
        day=data["day"],
        time=data["time"],
        phone=data["phone"],
        email=data["email"]
    )

    

    # Send HTML confirmation email with Booking ID included
    send_confirmation_email(
        to_email=data["email"],
        name=data["name"],
        service=data["service"],
        day=data["day"],
        time=data["time"],
        phone=data["phone"],
        booking_id=booking_id,
    )

    clear_session(session_id)
    return (
        f"🎉 **Appointment Confirmed!**\n\n"
        f"🔖 **Booking ID: {booking_id}** ← *Save this for cancellations*\n"
        f"👤 **Name:** {data['name']}\n"
        f"🏥 **Service:** {data['service'].capitalize()}\n"
        f"📅 **Day:** {data['day']}\n"
        f"⏰ **Time:** {data['time']}\n"
        f"📞 **Phone:** {data['phone']}\n"
        f"📧 **Email:** {data['email']}"
        f"✉️ A confirmation email with your Booking ID has been sent to **{data['email']}**.\n"
        f"We look forward to seeing you! 😊"
    )


# =============================================================
# HELPERS
# =============================================================

def _extract_service_from_text(text):
    text = text.lower()
    if any(w in text for w in ["dental", "dentist", "tooth", "teeth"]): return "dental"
    if any(w in text for w in ["general", "gp", "checkup", "fever"]):   return "general"
    if any(w in text for w in ["pediatric", "child", "kid", "baby"]):   return "pediatric"
    if any(w in text for w in ["specialist", "refer"]):                  return "specialist"
    return None

def _extract_time_from_text(text):
    match = re.search(r'\b(\d{1,2}(?::\d{2})?\s*(?:am|pm)?)\b', text.lower())
    return match.group(1) if match else None


# =============================================================
# SECTION 11: FAQ RESPONSES
# =============================================================

FAQ_RESPONSES = {
    "ask_hours": (
        "🕐 **Our Clinic Hours:**\n\n"
        "Monday – Friday: 8:00 AM – 8:00 PM\n"
        "Saturday: 9:00 AM – 5:00 PM\n"
        "Sunday: 10:00 AM – 2:00 PM\n\n"
        "We're closed on public holidays."
    ),
    "ask_services": (
        "🏥 **Our Services:**\n\n"
        "🦷 **Dental** — Cleaning, fillings, extractions, braces\n"
        "🩺 **General Practice** — Check-ups, fever, vaccinations\n"
        "👶 **Pediatric** — Children's health, growth monitoring\n"
        "🔬 **Specialist Consultations** — Referrals available\n\n"
        "Would you like to book an appointment for any of these?"
    ),
    "ask_cost": (
        "💰 **Consultation Fees:**\n\n"
        "General Check-up: $30 – $50\n"
        "Dental Consultation: $50 – $80\n"
        "Pediatric Visit: $40 – $60\n"
        "Specialist: $80 – $150\n\n"
        "Prices may vary. We accept cash, card, and most insurance."
    ),
    "ask_insurance": (
        "🛡️ **Insurance & Coverage:**\n\n"
        "We accept most major insurance providers including:\n"
        "AXA, Prudential, Great Eastern, NTUC Income, AIA\n\n"
        "We also accept MediSave for eligible treatments.\n"
        "Please bring your insurance card on the day of your visit."
    ),
    "greet": (
        "👋 Hello! Welcome to **EzeeAppointments**.\n\n"
        "I can help you with:\n"
        "📅 Booking an appointment\n"
        "❌ Cancelling a booking\n"
        "🕐 Clinic hours & services\n"
        "💰 Pricing & insurance\n\n"
        "What can I help you with today?"
    ),
    "goodbye": (
        "👋 Thank you for using EzeeAppointments!\n"
        "Stay healthy and see you soon. 😊"
    ),
    "unknown": (
        "🤔 I'm not sure I understood that.\n\n"
        "I can help you:\n"
        "• **Book** an appointment\n"
        "• **Cancel** a booking\n"
        "• Learn about **services**, **hours**, **pricing**, or **insurance**\n\n"
        "What would you like to do?"
    )
}


# =============================================================
# SECTION 12: MAIN RESPONSE ROUTER
# =============================================================

def get_response(user_message, session_id="default"):
    """
    Main entry point. Called by FastAPI for every user message.
    """
    session = get_session(session_id)
    entities = extract_entities(user_message)

    # Mid-flow: continue booking conversation
    if session["flow"] == "booking":
        return handle_booking_flow(session_id, user_message, entities)
# Mid-flow: continue cancel conversation
    if session["flow"] == "cancel":
        return handle_cancel_flow(session_id, user_message, entities)
    intent = classify_intent(user_message)

    if intent == "book_appointment":
        session["flow"] = "booking"
        session["step"] = None
        session["data"] = {}

        for field in ["service", "day", "time", "email"]:
            if field in entities:
                session["data"][field] = entities[field]

        return handle_booking_flow(session_id, user_message, entities)

    elif intent == "cancel_appointment":
        if "booking_id" in entities:
            from database import cancel_appointment
            return cancel_appointment(entities["booking_id"])
        
        # No booking ID yet — start cancel flow
        session["flow"] = "cancel"
        session["step"] = "awaiting_booking_id"
        return (
            "To cancel your appointment, please share your **Booking ID**.\n"
            "*(It looks like: EZE1234 — found in your confirmation email)*"
        )

    elif intent in FAQ_RESPONSES:
        return FAQ_RESPONSES[intent]

    else:
        return FAQ_RESPONSES["unknown"]
    

def handle_cancel_flow(session_id, user_message, entities):
    session = get_session(session_id)
    step = session.get("step")

    if step == "awaiting_booking_id":
        booking_id = entities.get("booking_id")
        if not booking_id:
            match = re.search(r'\b((EZE|CLN)\d{4})\b', user_message.upper())
            booking_id = match.group(1) if match else None

        if not booking_id:
            return "Please enter a valid Booking ID (e.g. **EZE1234**)."

        from database import cancel_appointment, get_appointment_raw
        result = cancel_appointment(booking_id)
        
        # Send cancellation email
        appt = get_appointment_raw(booking_id)
        if appt:
            from integrations import send_cancellation_email
            send_cancellation_email(
                to_email=appt["email"],
                name=appt["name"],
                service=appt["service"],
                day=appt["day"],
                time=appt["time"],
                booking_id=booking_id
            )

        clear_session(session_id)
        return result

    return FAQ_RESPONSES["unknown"]