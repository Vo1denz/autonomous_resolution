from __future__ import annotations

from datetime import datetime

from flask import Flask, jsonify, request

try:
    from .database import execute, fetch_all, fetch_one, insert_action
except ImportError:
    from database import execute, fetch_all, fetch_one, insert_action


app = Flask(__name__)

ISSUE_TO_MOCK_ENDPOINT = {
    "Password Reset": "mock_password_reset",
    "Account Locked": "mock_account_unlock",
    "VPN Access Issue": "mock_vpn_access",
    "Software Installation": "mock_software_install",
    "Email Access Issue": "mock_email_access",
}


def success(message: str, data=None, status_code: int = 200):
    return jsonify({"success": True, "message": message, "data": data}), status_code


def failure(message: str, status_code: int = 400, data=None):
    return jsonify({"success": False, "message": message, "data": data}), status_code


def get_json_payload() -> dict:
    return request.get_json(silent=True) or {}


@app.get("/health")
def health():
    return success("Backend is running", {"service": "autonomous-resolution-api"})


@app.get("/tickets")
def tickets():
    rows = fetch_all("SELECT * FROM tickets ORDER BY created_time DESC")
    return success("Tickets fetched", rows)


@app.get("/actions")
def actions():
    rows = fetch_all("SELECT * FROM actions ORDER BY action_id DESC LIMIT 200")
    return success("Actions fetched", rows)


@app.post("/create_ticket")
def create_ticket():
    payload = get_json_payload()
    required = ["ticket_id", "user_id", "issue_type", "priority"]
    missing = [field for field in required if not payload.get(field)]
    if missing:
        return failure(f"Missing required fields: {', '.join(missing)}")

    existing = fetch_one("SELECT ticket_id FROM tickets WHERE ticket_id = ?", (payload["ticket_id"],))
    if existing:
        return failure("Ticket ID already exists", 409)

    user = fetch_one("SELECT * FROM users WHERE user_id = ?", (payload["user_id"],))
    if not user:
        return failure("Invalid user ID", 404)

    issue_type = payload["issue_type"]
    manual_hours = float(payload.get("manual_estimated_hours", 2.0))
    auto_minutes = float(payload.get("automated_resolution_minutes", 10.0))
    created_time = payload.get("created_time") or datetime.now().isoformat(timespec="seconds")

    execute(
        """
        INSERT INTO tickets (
            ticket_id, user_id, user_name, department, issue_type, priority,
            created_time, approved_status, resolved_time, resolution_type, status,
            satisfaction_score, manual_estimated_hours, automated_resolution_minutes,
            time_saved_hours, cost_saved
        ) VALUES (?, ?, ?, ?, ?, ?, ?, 'Pending', NULL, 'Pending', 'Pending Approval',
            NULL, ?, ?, 0, 0)
        """,
        (
            payload["ticket_id"],
            user["user_id"],
            user["name"],
            user["department"],
            issue_type,
            payload["priority"],
            created_time,
            manual_hours,
            auto_minutes,
        ),
    )
    insert_action(payload["ticket_id"], "Ticket created", "Success", "New ticket submitted.")
    return success("Ticket created", fetch_one("SELECT * FROM tickets WHERE ticket_id = ?", (payload["ticket_id"],)), 201)


@app.get("/get_ticket/<ticket_id>")
def get_ticket(ticket_id: str):
    ticket = fetch_one("SELECT * FROM tickets WHERE ticket_id = ?", (ticket_id,))
    if not ticket:
        return failure("Ticket not found", 404)
    return success("Ticket fetched", ticket)


@app.post("/verify_user")
def verify_user():
    payload = get_json_payload()
    user_id = payload.get("user_id")
    if not user_id:
        return failure("Missing user_id")

    user = fetch_one("SELECT * FROM users WHERE user_id = ?", (user_id,))
    if not user:
        return failure("User not found", 404)

    is_verified = user["account_status"] in {"Active", "Locked"} and user["verification_status"] == "Verified"
    return success(
        "User verification completed",
        {
            "user": user,
            "verified": is_verified,
            "reason": "User is eligible for automation" if is_verified else "User failed verification checks",
        },
    )


@app.post("/approve_action")
def approve_action():
    payload = get_json_payload()
    ticket_id = payload.get("ticket_id")
    if not ticket_id:
        return failure("Missing ticket_id")

    ticket = fetch_one("SELECT * FROM tickets WHERE ticket_id = ?", (ticket_id,))
    if not ticket:
        return failure("Ticket not found", 404)
    if ticket["status"] == "Closed":
        return failure("Closed tickets cannot be approved")

    execute(
        "UPDATE tickets SET approved_status = 'Approved', status = 'Approved' WHERE ticket_id = ?",
        (ticket_id,),
    )
    insert_action(ticket_id, "Approval recorded", "Success", payload.get("approved_by", "Supervisor") + " approved automation.")
    return success("Ticket approved", fetch_one("SELECT * FROM tickets WHERE ticket_id = ?", (ticket_id,)))


@app.post("/close_ticket")
def close_ticket():
    payload = get_json_payload()
    ticket_id = payload.get("ticket_id")
    if not ticket_id:
        return failure("Missing ticket_id")

    ticket = fetch_one("SELECT * FROM tickets WHERE ticket_id = ?", (ticket_id,))
    if not ticket:
        return failure("Ticket not found", 404)
    if ticket["status"] == "Closed":
        return failure("Ticket is already closed")

    resolved_time = datetime.now().isoformat(timespec="seconds")
    resolution_type = payload.get("resolution_type", "AI")
    satisfaction_score = int(payload.get("satisfaction_score", 5))
    time_saved = max(float(ticket["manual_estimated_hours"]) - float(ticket["automated_resolution_minutes"]) / 60.0, 0)
    cost_saved = round(time_saved * 500, 2)

    execute(
        """
        UPDATE tickets
        SET status = 'Closed',
            resolved_time = ?,
            resolution_type = ?,
            satisfaction_score = ?,
            time_saved_hours = ?,
            cost_saved = ?
        WHERE ticket_id = ?
        """,
        (resolved_time, resolution_type, satisfaction_score, round(time_saved, 2), cost_saved, ticket_id),
    )
    insert_action(ticket_id, "Ticket closed", "Success", payload.get("notes", "Ticket closed after automation."))
    return success("Ticket closed", fetch_one("SELECT * FROM tickets WHERE ticket_id = ?", (ticket_id,)))


@app.get("/get_kpis")
def get_kpis():
    kpis = fetch_one("SELECT * FROM kpi_summary")
    return success("KPI summary fetched", kpis)


def mock_response(action_name: str):
    payload = get_json_payload()
    ticket_id = payload.get("ticket_id")
    if not ticket_id:
        return failure("Missing ticket_id")
    insert_action(ticket_id, action_name, "Success", f"{action_name} completed in mock IT system.")
    return success(f"{action_name} completed", {"ticket_id": ticket_id, "mock_system": "success"})


@app.post("/mock/password_reset")
def mock_password_reset():
    return mock_response("Password reset")


@app.post("/mock/account_unlock")
def mock_account_unlock():
    return mock_response("Account unlock")


@app.post("/mock/vpn_access")
def mock_vpn_access():
    return mock_response("VPN access update")


@app.post("/mock/software_install")
def mock_software_install():
    return mock_response("Software installation request")


@app.post("/mock/email_access")
def mock_email_access():
    return mock_response("Email access update")


@app.post("/notify_user")
def notify_user():
    payload = get_json_payload()
    ticket_id = payload.get("ticket_id")
    if not ticket_id:
        return failure("Missing ticket_id")
    insert_action(ticket_id, "Notification sent", "Success", payload.get("message", "User notified."))
    return success("Notification sent", {"ticket_id": ticket_id, "channel": "console/mock email"})


if __name__ == "__main__":
    app.run(debug=True, port=5000)
