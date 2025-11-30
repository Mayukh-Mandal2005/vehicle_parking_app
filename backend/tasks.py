import os
import csv
from datetime import datetime, timedelta
from email.message import EmailMessage
import smtplib

from celery_app import celery
from models.models import User, Reservation, ParkingSpot, ParkingLot
from models.database import db

# -------------------------------------------------------------------
# Helper: send_email (real SMTP if available, else console MOCK)
# -------------------------------------------------------------------


def send_email(to_email: str, subject: str, html_body: str, attachments=None):
    """
    Very simple email helper.

    Uses environment vars:
        SMTP_USER, SMTP_PASS

    - If they are set, it will send a real email via Gmail SMTP SSL.
    - If NOT set, it just prints a MOCK email into the Celery worker logs.
    """
    smtp_user = os.environ.get("SMTP_USER")
    smtp_pass = os.environ.get("SMTP_PASS")

    # MOCK mode (used in your local dev / viva)
    if not smtp_user or not smtp_pass:
        print("\n[EMAIL MOCK]")
        print("TO     :", to_email)
        print("SUBJECT:", subject)
        print("BODY   :", html_body[:300], "...")
        if attachments:
            print("ATTACH :", attachments)
        print("[/EMAIL MOCK]\n")
        return

    # Real email mode
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = smtp_user
    msg["To"] = to_email

    msg.set_content("This email requires an HTML-capable client.")
    msg.add_alternative(html_body, subtype="html")

    if attachments:
        for path in attachments:
            with open(path, "rb") as f:
                data = f.read()
            msg.add_attachment(
                data,
                maintype="text",
                subtype="csv",
                filename=os.path.basename(path),
            )

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
        smtp.login(smtp_user, smtp_pass)
        smtp.send_message(msg)


# -------------------------------------------------------------------
# a) Daily Reminder Job
# -------------------------------------------------------------------


@celery.task
def daily_reminder_job():
    """
    Runs daily via Celery beat.

    Simple logic:

    - For each user, check if they have any reservation whose start_time is today.
    - If not, send a reminder:
        "You haven't booked any parking spot today. Do you need one?"
    """
    from app import create_app
    flask_app = create_app()

    with flask_app.app_context():
        # today = datetime.utcnow().date()
        now = celery.now()  # timezone-aware, uses celery.conf.timezone
        today = now.date()
        
        users = User.query.all()
        sent_count = 0

        for user in users:
            # All reservations of this user with non-null start_time
            today_reservations = (
                Reservation.query.filter_by(user_id=user.id)
                .filter(Reservation.start_time.isnot(None))
                .all()
            )

            has_today_reservation = any(
                r.start_time.date() == today for r in today_reservations
            )

            if has_today_reservation:
                continue

            html = f"""
            <h3>Daily Parking Reminder</h3>
            <p>Hi <b>{user.username}</b>,</p>
            <p>You haven't booked any parking spot today.</p>
            <p>If you plan to take your vehicle out, remember to reserve a spot!</p>
            """

            send_email(
                user.email,
                "Daily Parking Reminder",
                html,
            )
            sent_count += 1

        print(
            f"[daily_reminder_job] Processed {len(users)} users, reminders sent to {sent_count} users."
        )
        return f"Daily reminders sent to {sent_count} users."


# -------------------------------------------------------------------
# b) Monthly Activity Report Job
# -------------------------------------------------------------------


@celery.task
def monthly_report_job():
    """
    Runs monthly via Celery beat.

    For each user:
    - Look at reservations in the last 30 days (approx "monthly").
    - Compute:
        * total reservations
        * total amount spent
        * most used parking lot
    - Send a HTML summary email (or MOCK).
    """
    from app import create_app
    flask_app = create_app()
    
    with flask_app.app_context():
        now = celery.now()
        since = now - timedelta(days=30)  # last 30 days

        users = User.query.all()
        report_count = 0

        for user in users:
            reservations = (
                Reservation.query.filter_by(user_id=user.id)
                .filter(Reservation.start_time.isnot(None))
                .filter(Reservation.start_time >= since)
                .all()
            )

            if not reservations:
                # no activity in last 30 days -> skip
                continue

            total_res = len(reservations)
            total_spent = sum((r.total_price or 0.0) for r in reservations)

            # Most used lot (by location string)
            lot_freq = {}
            for r in reservations:
                if not r.parking_spot or not r.parking_spot.parking_lot:
                    continue
                lot_loc = r.parking_spot.parking_lot.location
                lot_freq[lot_loc] = lot_freq.get(lot_loc, 0) + 1

            most_used_lot = None
            if lot_freq:
                most_used_lot = max(lot_freq.items(), key=lambda x: x[1])[0]

            # Detailed rows
            rows_html = ""
            for r in reservations:
                lot_loc = (
                    r.parking_spot.parking_lot.location
                    if r.parking_spot and r.parking_spot.parking_lot
                    else "N/A"
                )
                rows_html += f"""
                <tr>
                    <td>{r.id}</td>
                    <td>{lot_loc}</td>
                    <td>{r.vehicle_type}</td>
                    <td>{r.start_time}</td>
                    <td>{r.end_time}</td>
                    <td>{r.total_price}</td>
                </tr>
                """

            html = f"""
            <h2>Monthly Parking Activity Report</h2>
            <p>Hi <b>{user.username}</b>, here is your parking summary for the last 30 days.</p>
            <ul>
                <li>Total reservations: <b>{total_res}</b></li>
                <li>Total amount spent: <b>₹{total_spent:.2f}</b></li>
                <li>Most used lot: <b>{most_used_lot or "N/A"}</b></li>
            </ul>

            <h3>Detailed Reservations</h3>
            <table border="1" cellpadding="4" cellspacing="0">
                <tr>
                    <th>ID</th>
                    <th>Lot</th>
                    <th>Vehicle</th>
                    <th>Start</th>
                    <th>End</th>
                    <th>Total Price</th>
                </tr>
                {rows_html}
            </table>
            """

            send_email(
                user.email,
                "Your Monthly Parking Activity Report",
                html,
            )
            report_count += 1

        print(
            f"[monthly_report_job] Monthly reports generated for {report_count} users."
        )
        return f"Monthly reports sent for {report_count} users."


# -------------------------------------------------------------------
# c) CSV Export Job (user-triggered async)
# -------------------------------------------------------------------


@celery.task
def export_csv_job(user_id: int):
    """
    Async job triggered from API:
    - Fetch all completed reservations for the given user.
    - Dump them as CSV under backend/exports/.
    - Send a notification email (MOCK) that export is ready.
    """
    from app import create_app
    flask_app = create_app()
    
    with flask_app.app_context():
        user = User.query.get(user_id)
        if not user:
            print(f"[export_csv_job] User {user_id} not found")
            return "User not found"

        reservations = (
            Reservation.query.filter_by(user_id=user_id)
            .filter(Reservation.end_time.isnot(None))
            .order_by(Reservation.start_time.asc())
            .all()
        )

        os.makedirs("exports", exist_ok=True)
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        filename = f"exports/user_{user_id}_reservations_{timestamp}.csv"

        with open(filename, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(
                [
                    "reservation_id",
                    "lot_location",
                    "spot_number",
                    "vehicle_type",
                    "start_time",
                    "end_time",
                    "total_price",
                ]
            )

            for r in reservations:
                spot = r.parking_spot
                lot_loc = (
                    spot.parking_lot.location if spot and spot.parking_lot else "N/A"
                )
                spot_num = spot.spot_number if spot else "N/A"

                writer.writerow(
                    [
                        r.id,
                        lot_loc,
                        spot_num,
                        r.vehicle_type,
                        r.start_time,
                        r.end_time,
                        r.total_price,
                    ]
                )

        html = f"""
        <h3>CSV Export Ready</h3>
        <p>Hi <b>{user.username}</b>,</p>
        <p>Your parking history export has been generated.</p>
        <p>File path (on server): <code>{filename}</code></p>
        <p>(In a real deployment this file would be offered as a download or attached.)</p>
        """

        send_email(
            user.email,
            "Your Parking CSV Export is Ready",
            html,
            attachments=[filename],
        )

        print(f"[export_csv_job] CSV generated for user {user.email}: {filename}")
        return f"CSV generated: {filename}"


# -------------------------------------------------------------------
# Simple sanity task for demos
# -------------------------------------------------------------------


@celery.task
def test_task():
    print("✅ Celery task executed successfully")
    return "Task ran!"
