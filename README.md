# Autonomous Resolution & Executive Dashboard

 The project simulates an IT service desk where tickets are created, approved, automatically resolved through mock APIs, logged for audit, and displayed in a Streamlit executive dashboard.

## Objective

Build a simple IT service automation system that can:

- Create and store service tickets.
- Verify users before automation.
- Require approval before an automated action runs.
- Trigger mock IT actions such as password reset, account unlock, VPN access, software installation, and email access.
- Send a mock notification after resolution.
- Close tickets automatically.
- Show business KPIs in an executive dashboard.

## Tech Stack

| Area | Tools |
| --- | --- |
| Backend | Python, Flask |
| Database | SQLite, CSV |
| Automation | Python, Requests, Flask mock APIs |
| Dashboard | Streamlit, Pandas, Plotly |
| Testing | Python unittest |

## Project Structure

```text
autonomous resolution project/
├── automation/
│   └── automation_bot.py
├── backend/
│   ├── app.py
│   └── database.py
├── dashboard/
│   └── streamlit_app.py
├── data/
│   ├── autonomous_resolution.db
│   ├── sample_tickets.csv
│   ├── sample_users.csv
│   ├── schema.sql
│   └── seed_data.py
├── tests/
│   └── test_smoke.py
├── README.md
└── requirements.txt
```

## Dataset

The project uses a generated sample dataset with:

- 20 users
- 50 service tickets
- Multiple issue types: password reset, account locked, VPN access issue, software installation, and email access issue
- Ticket priorities: Low, Medium, High, and Critical
- Ticket states: Open, Pending Approval, Approved, and Closed
- KPI fields: manual estimated hours, automated resolution minutes, time saved, cost saved, and satisfaction score

Regenerate the database and CSV files with:

```powershell
python data\seed_data.py
```

## Database Design

| Table / View | Purpose |
| --- | --- |
| `users` | Stores user profile, department, account status, and verification status. |
| `tickets` | Stores ticket lifecycle, approval state, resolution state, and KPI fields. |
| `actions` | Stores audit logs for ticket creation, approval, mock action, notification, and closure. |
| `kpi_summary` | SQLite view that calculates dashboard KPIs. |

## Backend APIs

Start the Flask backend:

```powershell
python backend\app.py
```

Backend URL:

```text
http://127.0.0.1:5000
```

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/health` | Check whether the backend is running. |
| GET | `/tickets` | Fetch all tickets. |
| GET | `/get_ticket/<ticket_id>` | Fetch one ticket by ID. |
| POST | `/create_ticket` | Create a new service ticket. |
| POST | `/verify_user` | Verify whether a user can be automated. |
| POST | `/approve_action` | Approve a ticket for automation. |
| POST | `/close_ticket` | Close a ticket and update KPI fields. |
| GET | `/get_kpis` | Return executive KPI summary. |
| GET | `/actions` | Return latest action logs. |

Mock API endpoints:

| Endpoint | Simulated Action |
| --- | --- |
| `/mock/password_reset` | Password reset |
| `/mock/account_unlock` | Account unlock |
| `/mock/vpn_access` | VPN access update |
| `/mock/software_install` | Software installation request |
| `/mock/email_access` | Email access update |
| `/notify_user` | Mock user notification |

## Automation Workflow

The automation bot follows this sequence:

1. Fetch the ticket from the Flask backend.
2. Stop if the ticket is already closed.
3. Stop if the ticket is not approved.
4. Verify the user.
5. Call the correct mock IT service API.
6. Send a mock notification.
7. Close the ticket.
8. Store action logs in SQLite.

Demo command:

```powershell
Invoke-RestMethod -Uri http://127.0.0.1:5000/approve_action -Method Post -ContentType 'application/json' -Body '{"ticket_id":"TKT0029","approved_by":"Faculty Demo"}'
python automation\automation_bot.py TKT0029
```

## Streamlit Dashboard

Run the dashboard:

```powershell
streamlit run dashboard\streamlit_app.py
```

Dashboard features:

- Total tickets
- AI-resolved tickets
- MTTR reduction
- Time saved
- Cost saved
- Average satisfaction score
- Filters for issue type, priority, department, and status
- Tickets by status chart
- Issue category volume chart
- Priority mix chart
- Cost saved by issue type chart
- Monthly ticket trend
- Ticket detail table
- Latest automation action logs

## KPI Formulas

| KPI | Formula |
| --- | --- |
| Total Tickets | Count of all tickets |
| AI Resolved Tickets | Closed tickets where `resolution_type = AI` |
| Average Resolution Time | `resolved_time - created_time` |
| MTTR Reduction | Manual estimated hours compared with automated resolution minutes |
| Time Saved | `manual_estimated_hours - automated_resolution_minutes / 60` |
| Cost Saved | `time_saved_hours * 500` |
| Satisfaction Score | Average of ticket satisfaction scores |

## Setup

Create a virtual environment and install dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python data\seed_data.py
```

## Run Tests

```powershell
python -m unittest discover -s tests
```

The smoke tests verify:

- The seed database contains 50 tickets.
- The backend health endpoint works.
- The KPI endpoint returns the expected ticket count.

## Final Demo Flow

1. Start the Flask backend.
2. Open the Streamlit dashboard.
3. Approve ticket `TKT0029`.
4. Run the automation bot for `TKT0029`.
5. Show the action logs.
6. Refresh the dashboard.
7. Explain updated KPI values such as AI resolved tickets, time saved, MTTR reduction, cost saved, and satisfaction score.

## Expected Output

- 50-ticket dataset in CSV and SQLite format.
- Working Flask backend APIs.
- Python automation bot with mock IT resolution flow.
- Streamlit executive dashboard.
- README documentation for setup, usage, architecture, APIs, KPIs, and demo.

## Future Scope

- Add login and role-based access control.
- Connect notification to real email or Teams.
- Add real approval screens.
- Deploy backend and dashboard.
- Replace mock APIs with real enterprise IT integrations.
