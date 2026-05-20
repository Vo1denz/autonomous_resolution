from __future__ import annotations

import csv
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path


ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "autonomous_resolution.db"
SCHEMA_PATH = ROOT / "schema.sql"
TICKETS_CSV = ROOT / "sample_tickets.csv"
USERS_CSV = ROOT / "sample_users.csv"

SUPPORT_COST_PER_HOUR = 500

DEPARTMENTS = ["Finance", "HR", "IT", "Sales", "Operations", "Marketing"]
ISSUE_TYPES = [
    "Password Reset",
    "Account Locked",
    "VPN Access Issue",
    "Software Installation",
    "Email Access Issue",
]
PRIORITIES = ["Low", "Medium", "High", "Critical"]
ROLES = ["Analyst", "Manager", "Executive", "Associate", "Engineer"]

MANUAL_HOURS = {
    "Password Reset": 1.5,
    "Account Locked": 2.0,
    "VPN Access Issue": 3.0,
    "Software Installation": 4.0,
    "Email Access Issue": 2.5,
}

AUTO_MINUTES = {
    "Password Reset": 8,
    "Account Locked": 12,
    "VPN Access Issue": 18,
    "Software Installation": 25,
    "Email Access Issue": 15,
}


def make_users() -> list[dict[str, str]]:
    first_names = [
        "Aarav", "Isha", "Rohan", "Meera", "Kabir", "Ananya", "Arjun",
        "Diya", "Vihaan", "Tara", "Nikhil", "Sara", "Dev", "Priya",
        "Karan", "Neha", "Aditya", "Kavya", "Rahul", "Sneha",
    ]
    users = []
    for index, name in enumerate(first_names, start=1):
        department = DEPARTMENTS[index % len(DEPARTMENTS)]
        status = "Locked" if index in {4, 11, 17} else "Active"
        verification = "Pending" if index in {8, 16} else "Verified"
        users.append(
            {
                "user_id": f"U{index:03d}",
                "name": name,
                "email": f"{name.lower()}@company.example",
                "department": department,
                "role": ROLES[index % len(ROLES)],
                "account_status": status,
                "verification_status": verification,
            }
        )
    return users


def make_tickets(users: list[dict[str, str]]) -> list[dict[str, object]]:
    base_time = datetime(2026, 5, 1, 9, 0, 0)
    tickets: list[dict[str, object]] = []

    for index in range(1, 51):
        user = users[(index - 1) % len(users)]
        issue = ISSUE_TYPES[(index - 1) % len(ISSUE_TYPES)]
        priority = PRIORITIES[(index + 1) % len(PRIORITIES)]
        created_time = base_time + timedelta(hours=index * 5)

        if index <= 28:
            status = "Closed"
            approved_status = "Approved"
            resolution_type = "AI" if index % 4 != 0 else "Manual"
            auto_minutes = AUTO_MINUTES[issue]
            resolved_delta = timedelta(minutes=auto_minutes if resolution_type == "AI" else int(MANUAL_HOURS[issue] * 60))
            resolved_time = created_time + resolved_delta
            satisfaction_score = 5 if resolution_type == "AI" else 4
        elif index <= 38:
            status = "Approved"
            approved_status = "Approved"
            resolution_type = "Pending"
            resolved_time = None
            satisfaction_score = None
        elif index <= 45:
            status = "Pending Approval"
            approved_status = "Pending"
            resolution_type = "Pending"
            resolved_time = None
            satisfaction_score = None
        else:
            status = "Open"
            approved_status = "Pending"
            resolution_type = "Pending"
            resolved_time = None
            satisfaction_score = None

        manual_hours = MANUAL_HOURS[issue]
        automated_minutes = AUTO_MINUTES[issue]
        if status == "Closed" and resolution_type == "AI":
            time_saved = round(manual_hours - automated_minutes / 60, 2)
            cost_saved = round(time_saved * SUPPORT_COST_PER_HOUR, 2)
        else:
            time_saved = 0.0
            cost_saved = 0.0

        tickets.append(
            {
                "ticket_id": f"TKT{index:04d}",
                "user_id": user["user_id"],
                "user_name": user["name"],
                "department": user["department"],
                "issue_type": issue,
                "priority": priority,
                "created_time": created_time.isoformat(timespec="seconds"),
                "approved_status": approved_status,
                "resolved_time": resolved_time.isoformat(timespec="seconds") if resolved_time else "",
                "resolution_type": resolution_type,
                "status": status,
                "satisfaction_score": satisfaction_score,
                "manual_estimated_hours": manual_hours,
                "automated_resolution_minutes": automated_minutes,
                "time_saved_hours": time_saved,
                "cost_saved": cost_saved,
            }
        )
    return tickets


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def seed_database(users: list[dict[str, str]], tickets: list[dict[str, object]]) -> None:
    if DB_PATH.exists():
        DB_PATH.unlink()

    connection = sqlite3.connect(DB_PATH)
    try:
        connection.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        connection.executemany(
            """
            INSERT INTO users (
                user_id, name, email, department, role, account_status, verification_status
            ) VALUES (
                :user_id, :name, :email, :department, :role, :account_status, :verification_status
            )
            """,
            users,
        )
        connection.executemany(
            """
            INSERT INTO tickets (
                ticket_id, user_id, user_name, department, issue_type, priority,
                created_time, approved_status, resolved_time, resolution_type, status,
                satisfaction_score, manual_estimated_hours, automated_resolution_minutes,
                time_saved_hours, cost_saved
            ) VALUES (
                :ticket_id, :user_id, :user_name, :department, :issue_type, :priority,
                :created_time, :approved_status, NULLIF(:resolved_time, ''), :resolution_type,
                :status, :satisfaction_score, :manual_estimated_hours,
                :automated_resolution_minutes, :time_saved_hours, :cost_saved
            )
            """,
            tickets,
        )
        seed_actions = [
            (
                ticket["ticket_id"],
                "Historical ticket imported",
                "Success",
                ticket["created_time"],
                f"Seeded {ticket['status']} ticket for {ticket['issue_type']}.",
            )
            for ticket in tickets
        ]
        connection.executemany(
            """
            INSERT INTO actions (ticket_id, action_name, action_status, action_time, message)
            VALUES (?, ?, ?, ?, ?)
            """,
            seed_actions,
        )
        connection.commit()
    finally:
        connection.close()


def main() -> None:
    users = make_users()
    tickets = make_tickets(users)
    write_csv(USERS_CSV, users)
    write_csv(TICKETS_CSV, tickets)
    seed_database(users, tickets)
    print(f"Created {DB_PATH}")
    print(f"Created {USERS_CSV}")
    print(f"Created {TICKETS_CSV}")


if __name__ == "__main__":
    main()
