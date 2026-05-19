"""Tests for data_act_iot_kit.decisions."""

from __future__ import annotations

from data_act_iot_kit.decisions import (
    AccessRequest,
    DecisionKind,
    evaluate_request,
)


def _req(**kwargs: object) -> AccessRequest:
    defaults: dict[str, object] = {
        "user_id": "u-001",
        "product_id": "tractor-42",
        "scope": ["engine.rpm", "engine.temp"],
        "is_third_party": False,
        "user_consent_present": True,
        "third_party_purpose": "",
        "contains_trade_secret": False,
    }
    defaults.update(kwargs)
    return AccessRequest(**defaults)  # type: ignore[arg-type]


def test_user_request_default_grant_art4() -> None:
    d = evaluate_request(_req())
    assert d.kind == DecisionKind.GRANT
    assert d.clause_id == "art-4(1)"
    assert "Art. 4(1)" in d.rationale
    assert d.granted_scope == ["engine.rpm", "engine.temp"]
    assert d.rejected_scope == []


def test_third_party_without_consent_rejected_art5() -> None:
    d = evaluate_request(_req(is_third_party=True, user_consent_present=False))
    assert d.kind == DecisionKind.REJECT
    assert d.clause_id == "art-5(1)"


def test_third_party_competing_product_rejected_art5_11() -> None:
    d = evaluate_request(
        _req(
            is_third_party=True,
            user_consent_present=True,
            third_party_purpose="Build a competing-product line based on aggregated telemetry.",
        )
    )
    assert d.kind == DecisionKind.REJECT
    assert d.clause_id == "art-5(11)"


def test_third_party_legitimate_purpose_granted() -> None:
    d = evaluate_request(
        _req(
            is_third_party=True,
            user_consent_present=True,
            third_party_purpose="Predictive maintenance for the user's fleet.",
        )
    )
    assert d.kind == DecisionKind.GRANT


def test_trade_secret_limited_art4_6() -> None:
    d = evaluate_request(
        _req(
            scope=["engine.rpm", "ts:proprietary-control-loop"],
            contains_trade_secret=True,
        )
    )
    assert d.kind == DecisionKind.LIMIT
    assert d.clause_id == "art-4(6)"
    assert d.granted_scope == ["engine.rpm"]
    assert d.rejected_scope == ["ts:proprietary-control-loop"]


def test_decision_as_dict_json_serializable() -> None:
    import json
    d = evaluate_request(_req())
    json.dumps(d.as_dict())  # must not raise


def test_clause_text_included_verbatim() -> None:
    """The verbatim regulation text must travel with the decision."""
    d = evaluate_request(_req())
    assert len(d.clause_text) > 100
    assert "machine-readable" in d.clause_text


def test_third_party_rejection_preserves_full_scope() -> None:
    d = evaluate_request(
        _req(
            scope=["engine.rpm", "engine.temp", "battery.cycles"],
            is_third_party=True,
            user_consent_present=False,
        )
    )
    assert d.rejected_scope == ["engine.rpm", "engine.temp", "battery.cycles"]
    assert d.granted_scope == []
