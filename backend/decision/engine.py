from __future__ import annotations

from typing import Any

from schemas.sdk import SDKDecision


class DecisionEngine:
    def decide(self, context: dict[str, Any]) -> SDKDecision:
        error_count = int(context.get("error_count") or 0)
        stuck_duration = int(context.get("stuck_duration") or 0)
        rage_clicks = int(context.get("rage_clicks") or 0)
        uploaded_docs = context.get("uploaded_docs") or []
        extracted_fields = context.get("extracted_fields") or {}
        validated = bool(context.get("validated"))
        form_completion = int(context.get("form_completion") or context.get("completion_percent") or 0)

        if error_count >= 3 or stuck_duration >= 45 or rage_clicks >= 3:
            return SDKDecision(
                action="escalate",
                confidence=88,
                reason="User friction crossed the escalation threshold.",
            )
        if uploaded_docs and not extracted_fields:
            return SDKDecision(
                action="extract",
                confidence=92,
                reason="Documents are available and extraction has not completed.",
            )
        if extracted_fields and not validated:
            return SDKDecision(
                action="validate",
                confidence=90,
                reason="Extracted fields are ready for validation.",
            )
        if validated and extracted_fields and form_completion < 95:
            return SDKDecision(
                action="autofill",
                confidence=94,
                reason="Validated data can safely fill remaining form fields.",
                fields=extracted_fields,
            )
        return SDKDecision(
            action="wait",
            confidence=76,
            reason="Session is healthy; continue observing user behavior.",
        )
