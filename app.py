
from flask import Flask, render_template, request, jsonify, redirect, url_for, session
from database import create_table, get_connection
import sqlite3

app = Flask(__name__)
app.secret_key = "bridal_admin_secret_2026"

create_table()


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/services")
def services():
    return render_template("services.html")


@app.route("/booking")
def booking():
    message = ""

    if request.args.get("success") == "1":
        message = "Your appointment has been booked successfully!"

    elif request.args.get("error") == "1":
        message = "This service is already booked for the selected date."

    return render_template("booking.html", message=message)


# Get booked dates separately for each service
@app.route("/api/booked-dates")
def booked_dates():

    service = request.args.get("service", "").strip()

    if service not in ["Makeup", "Mehendi"]:
        return jsonify([])

    conn = get_connection()

    appointments = conn.execute(
        "SELECT event_date FROM appointments WHERE service = ?",
        (service,)
    ).fetchall()

    conn.close()

    dates = [row["event_date"] for row in appointments]

    return jsonify(dates)


# Save appointment in database

@app.route("/book", methods=["POST"])
def book():

    customer_name = request.form.get("customer_name")
    phone = request.form.get("phone")
    service = request.form.get("service")
    event_dates = request.form.get("event_dates", "")
    event_time = request.form.get("event_time")
    venue = request.form.get("venue")
    notes = request.form.get("notes")

    selected_dates = [
        d.strip() for d in event_dates.split(",") if d.strip()
    ]

    if not all([customer_name, phone, service,
                event_time, venue]) or not selected_dates:
        return "Please fill in all required details and select dates.", 400

    if service not in ["Makeup", "Mehendi"]:
        return "Invalid service selected.", 400

    conn = get_connection()

    try:
        for event_date in selected_dates:

            conn.execute("""
                INSERT INTO appointments
                (customer_name, phone, service, event_date,
                 event_time, venue, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                customer_name,
                phone,
                service,
                event_date,
                event_time,
                venue,
                notes
            ))

        conn.commit()
        conn.close()

        return redirect(url_for("booking", success=1))

    except sqlite3.IntegrityError:
        conn.rollback()
        conn.close()
        return "One or more selected dates are already booked. Please go back and select available dates.", 400


    customer_name = request.form.get("customer_name")
    phone = request.form.get("phone")
    service = request.form.get("service")
    event_date = request.form.get("event_date")
    event_time = request.form.get("event_time")
    venue = request.form.get("venue")
    notes = request.form.get("notes")

    if not all([customer_name, phone, service,
                event_date, event_time, venue]):
        return "Please fill in all required details and select a date.", 400

    if service not in ["Makeup", "Mehendi"]:
        return "Invalid service selected.", 400

    conn = get_connection()

    try:
        conn.execute("""
            INSERT INTO appointments
            (customer_name, phone, service, event_date,
             event_time, venue, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            customer_name,
            phone,
            service,
            event_date,
            event_time,
            venue,
            notes
        ))

        conn.commit()
        conn.close()

        return redirect(url_for("booking", success=1))

    except sqlite3.IntegrityError:
        conn.close()
        return redirect(url_for("booking", error=1))


# ADMIN LOGIN PAGE
@app.route("/admin")
def admin():
    return render_template("admin_login.html")


# CHECK ADMIN LOGIN
@app.route("/admin-login", methods=["POST"])
def admin_login():

    username = request.form.get("username")
    password = request.form.get("password")

    if username == "admin" and password == "admin123":

        session["admin_logged_in"] = True

        return redirect(url_for("admin_dashboard"))

    return render_template(
        "admin_login.html",
        error="Invalid username or password!"
    )


# TEMPORARY ADMIN DASHBOARD

@app.route("/admin-dashboard")
def admin_dashboard():

    if not session.get("admin_logged_in"):
        return redirect(url_for("admin"))

    status = request.args.get("status")
    service = request.args.get("service")

    conn = get_connection()

    total = conn.execute(
        "SELECT COUNT(*) FROM appointments"
    ).fetchone()[0]

    pending = conn.execute(
        "SELECT COUNT(*) FROM appointments WHERE status='Pending'"
    ).fetchone()[0]

    approved = conn.execute(
        "SELECT COUNT(*) FROM appointments WHERE status='Approved'"
    ).fetchone()[0]

    query = "SELECT * FROM appointments WHERE 1=1"
    params = []

    if status in ["Pending", "Approved", "Rejected"]:
        query += " AND status = ?"
        params.append(status)

    if service in ["Makeup", "Mehendi"]:
        query += " AND service = ?"
        params.append(service)

    query += " ORDER BY id DESC"

    orders = conn.execute(query, params).fetchall()

    conn.close()

    heading = "All Orders"

    if status:
        heading = status + " Orders"

    if service:
        heading = service + " Orders"

    return render_template(
        "admin_dashboard.html",
        orders=orders,
        total=total,
        pending=pending,
        approved=approved,
        heading=heading
    )


# Accept or reject an order
@app.route("/update-order/<int:order_id>", methods=["POST"])
def update_order(order_id):

    if not session.get("admin_logged_in"):
        return redirect(url_for("admin"))

    status = request.form.get("status")

    if status not in ["Approved", "Rejected"]:
        return redirect(url_for("admin_dashboard"))

    conn = get_connection()

    conn.execute(
        "UPDATE appointments SET status = ? WHERE id = ? AND status = 'Pending'",
        (status, order_id)
    )

    conn.commit()
    conn.close()

    return redirect(url_for("admin_dashboard"))


# ADMIN LOGOUT
@app.route("/admin-logout")
def admin_logout():

    session.pop("admin_logged_in", None)

    return redirect(url_for("admin"))


# RUN FLASK APPLICATION
if __name__ == "__main__":
    app.run(debug=True)
