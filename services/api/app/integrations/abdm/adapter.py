from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.core.config import get_settings


class AbdmSandboxAdapter:
    """
    Clearly labeled ABDM / ABHA mock & sandbox adapter.
    IMPORTANT:
    - Never fabricates real ABHA numbers.
    - Never claims official NHA certification or live government connectivity.
    """

    def __init__(self) -> None:
        self.settings = get_settings()

    def get_status(self) -> dict[str, Any]:
        return {
            "mode": self.settings.ABDM_MODE,
            "official_connection": False,
            "certification_status": "Not Certified — Development Sandbox Adapter Only",
            "capabilities": [
                "abha_link_workflow_simulation",
                "hip_data_package_preview",
                "hiu_consent_request_preview",
                "hfr_hpr_directory_stub",
                "fhir_r4_bundle_exchange",
            ],
            "base_url": self.settings.ABDM_BASE_URL if self.settings.ABDM_MODE == "sandbox" else "mock://local",
            "notice": (
                "Official ABDM integration requires NHA sandbox/production onboarding, "
                "client credentials, Fidelius encryption compliance, and security audit."
            ),
        }

    def initiate_abha_link_preview(self, user_input_identifier: str) -> dict[str, Any]:
        masked = user_input_identifier[-4:].rjust(len(user_input_identifier), "*") if user_input_identifier else "****"
        return {
            "adapter_mode": self.settings.ABDM_MODE,
            "is_simulated": True,
            "verified_by_government": False,
            "transaction_id": f"MOCK-ABDM-{int(datetime.now(timezone.utc).timestamp())}",
            "masked_reference": masked,
            "message": (
                "ABHA linking request recorded in MOCK/SANDBOX mode only. "
                "No live government verification was performed and no ABHA number was generated."
            ),
        }

    def lookup_hfr_facility_stub(self, query: str) -> list[dict[str, Any]]:
        return [
            {
                "hfr_id": "SANDBOX-HFR-DEMO-01",
                "name": "Deccan Care Hospital (Synthetic Sandbox Entry)",
                "city": "Hyderabad",
                "state": "Telangana",
                "is_mock": True,
            },
            {
                "hfr_id": "SANDBOX-HFR-DEMO-02",
                "name": "Godavari Multi-Specialty Hospital (Synthetic Sandbox Entry)",
                "city": "Visakhapatnam",
                "state": "Andhra Pradesh",
                "is_mock": True,
            },
        ]


abdm_adapter = AbdmSandboxAdapter()
