import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from decision.engine import DecisionEngine


def assert_decision(context, expected):
    decision = DecisionEngine().decide(context)
    assert decision.action == expected, f"expected {expected}, got {decision.action}"


def main():
    assert_decision({}, "wait")
    assert_decision({"uploaded_docs": ["aadhaar"]}, "extract")
    assert_decision({"extracted_fields": {"name": "Sasmit"}}, "validate")
    assert_decision({"extracted_fields": {"name": "Sasmit"}, "validated": True, "form_completion": 70}, "autofill")
    assert_decision({"error_count": 3}, "escalate")
    print("sdk decision tests passed")


if __name__ == "__main__":
    main()
