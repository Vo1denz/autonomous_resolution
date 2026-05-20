PRAGMA foreign_keys = ON;

DROP VIEW IF EXISTS kpi_summary;
DROP TABLE IF EXISTS actions;
DROP TABLE IF EXISTS tickets;
DROP TABLE IF EXISTS users;

CREATE TABLE users (
    user_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    department TEXT NOT NULL,
    role TEXT NOT NULL,
    account_status TEXT NOT NULL CHECK (account_status IN ('Active', 'Locked', 'Inactive')),
    verification_status TEXT NOT NULL CHECK (verification_status IN ('Verified', 'Pending', 'Failed'))
);

CREATE TABLE tickets (
    ticket_id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    user_name TEXT NOT NULL,
    department TEXT NOT NULL,
    issue_type TEXT NOT NULL,
    priority TEXT NOT NULL CHECK (priority IN ('Low', 'Medium', 'High', 'Critical')),
    created_time TEXT NOT NULL,
    approved_status TEXT NOT NULL CHECK (approved_status IN ('Pending', 'Approved', 'Rejected')),
    resolved_time TEXT,
    resolution_type TEXT NOT NULL CHECK (resolution_type IN ('AI', 'Manual', 'Pending')),
    status TEXT NOT NULL CHECK (status IN ('Open', 'Pending Approval', 'Approved', 'Closed', 'Failed')),
    satisfaction_score INTEGER CHECK (satisfaction_score BETWEEN 1 AND 5),
    manual_estimated_hours REAL NOT NULL,
    automated_resolution_minutes REAL NOT NULL,
    time_saved_hours REAL NOT NULL,
    cost_saved REAL NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);

CREATE TABLE actions (
    action_id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticket_id TEXT NOT NULL,
    action_name TEXT NOT NULL,
    action_status TEXT NOT NULL CHECK (action_status IN ('Success', 'Failed', 'Skipped')),
    action_time TEXT NOT NULL,
    message TEXT NOT NULL,
    FOREIGN KEY (ticket_id) REFERENCES tickets(ticket_id)
);

CREATE VIEW kpi_summary AS
SELECT
    COUNT(*) AS total_tickets,
    SUM(CASE WHEN status = 'Closed' THEN 1 ELSE 0 END) AS closed_tickets,
    SUM(CASE WHEN status IN ('Open', 'Pending Approval', 'Approved') THEN 1 ELSE 0 END) AS active_tickets,
    SUM(CASE WHEN approved_status = 'Approved' THEN 1 ELSE 0 END) AS approved_tickets,
    SUM(CASE WHEN resolution_type = 'AI' AND status = 'Closed' THEN 1 ELSE 0 END) AS ai_resolved_tickets,
    ROUND(AVG(CASE WHEN resolved_time IS NOT NULL THEN
        (julianday(resolved_time) - julianday(created_time)) * 24.0
    END), 2) AS avg_resolution_hours,
    ROUND(SUM(time_saved_hours), 2) AS total_time_saved_hours,
    ROUND(SUM(cost_saved), 2) AS total_cost_saved,
    ROUND(AVG(satisfaction_score), 2) AS avg_satisfaction_score,
    ROUND(AVG(CASE WHEN resolution_type = 'AI' AND status = 'Closed' THEN
        ((manual_estimated_hours - (automated_resolution_minutes / 60.0)) / manual_estimated_hours) * 100.0
    END), 2) AS mttr_reduction_percent
FROM tickets;
