from __future__ import annotations

import argparse
from dataclasses import dataclass

import requests


MOCK_ENDPOINTS = {
    "Password Reset": "/mock/password_reset",
    "Account Locked": "/mock/account_unlock",
    "VPN Access Issue": "/mock/vpn_access",
    "Software Installation": "/mock/software_install",
    "Email Access Issue": "/mock/email_access",
}


@dataclass
class AutomationResult:
    ticket_id: str
    success: bool
    message: str


class AutomationBot:
    def __init__(self, base_url: str = "http://127.0.0.1:5000") -> None:
        self.base_url = base_url.rstrip("/")

    def _get(self, path: str) -> dict:
        response = requests.get(f"{self.base_url}{path}", timeout=10)
        response.raise_for_status()
        return response.json()

    def _post(self, path: str, payload: dict) -> dict:
        response = requests.post(f"{self.base_url}{path}", json=payload, timeout=10)
        response.raise_for_status()
        return response.json()

    def run(self, ticket_id: str) -> AutomationResult:
        ticket_response = self._get(f"/get_ticket/{ticket_id}")
        ticket = ticket_response["data"]

        if ticket["status"] == "Closed":
            return AutomationResult(ticket_id, False, "Ticket is already closed.")
        if ticket["approved_status"] != "Approved":
            return AutomationResult(ticket_id, False, "Ticket is not approved for automation.")

        verification = self._post("/verify_user", {"user_id": ticket["user_id"]})
        if not verification["data"]["verified"]:
            return AutomationResult(ticket_id, False, verification["data"]["reason"])

        mock_endpoint = MOCK_ENDPOINTS.get(ticket["issue_type"])
        if not mock_endpoint:
            return AutomationResult(ticket_id, False, f"No mock endpoint configured for {ticket['issue_type']}.")

        self._post(mock_endpoint, {"ticket_id": ticket_id, "user_id": ticket["user_id"]})
        self._post(
            "/notify_user",
            {
                "ticket_id": ticket_id,
                "message": f"{ticket['issue_type']} has been resolved and the user has been notified.",
            },
        )
        self._post(
            "/close_ticket",
            {
                "ticket_id": ticket_id,
                "resolution_type": "AI",
                "satisfaction_score": 5,
                "notes": "Ticket closed by automation bot.",
            },
        )
        return AutomationResult(ticket_id, True, "Automation completed successfully.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run autonomous ticket resolution.")
    parser.add_argument("ticket_id", help="Ticket ID to resolve, for example TKT0029")
    parser.add_argument("--base-url", default="http://127.0.0.1:5000", help="Flask API base URL")
    args = parser.parse_args()

    result = AutomationBot(args.base_url).run(args.ticket_id)
    print(f"{result.ticket_id}: {result.message}")
    raise SystemExit(0 if result.success else 1)


if __name__ == "__main__":
    main()
