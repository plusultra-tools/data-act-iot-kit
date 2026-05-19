"""Access-decision engine for /user-data-access endpoint.

Maps each accept/reject/limit decision to the specific Art. of Reg. (EU)
2023/2854 (EU Data Act) that authorises it. Verbatim citation text is in
`data_act_iot_kit.citations` and travels with every emitted decision.
"""

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import Any


class DecisionKind(str, enum.Enum):
    GRANT = "grant"
    REJECT = "reject"
    LIMIT = "limit"  # partial grant with scope restrictions


# Verbatim-cited rationale per decision. (clause_id, verbatim_text)
_CLAUSE_REJECT_NO_CONSENT = (
    "art-5(1)",
    (
        "Upon request from a user, or from a party acting on behalf of a user, "
        "the data holder shall make readily available product data, as well as "
        "the relevant metadata necessary to interpret and use those data, to a "
        "third party, without undue delay, of the same quality as is available "
        "to the data holder, easily, securely, free of charge to the user, in a "
        "comprehensive, structured, commonly used and machine-readable format."
    ),
)
_CLAUSE_GRANT_USER_RIGHT = (
    "art-4(1)",
    (
        "Where data cannot be directly accessed by the user from the connected "
        "product or related service, data holders shall make readily available, "
        "as well as the relevant metadata necessary to interpret and use those "
        "data, to the user without undue delay, of the same quality as is "
        "available to the data holder, easily, securely, free of charge, in a "
        "comprehensive, structured, commonly used and machine-readable format."
    ),
)
_CLAUSE_LIMIT_TRADE_SECRET = (
    "art-4(6)",
    (
        "Trade secrets shall be disclosed only where the data holder and the "
        "user take all necessary measures prior to the disclosure to preserve "
        "their confidentiality in particular with respect to third parties. "
        "The data holder or, where they are not the same person, the trade "
        "secret holder shall identify the data which are protected as trade "
        "secrets, including in the relevant metadata, and shall agree with "
        "the user proportionate technical and organisational measures necessary "
        "to preserve the confidentiality of the shared data."
    ),
)
_CLAUSE_REJECT_COMPETITOR = (
    "art-5(11)",
    (
        "The user shall not use the data obtained pursuant to a request made "
        "under paragraph 1 to develop a product that competes with the product "
        "from which the data originate, nor share the data with another third "
        "party for that purpose."
    ),
)


@dataclass(frozen=True)
class AccessRequest:
    """An incoming /user-data-access request after authentication.

    Attributes:
        user_id: Authenticated user identifier (Art. 4(1) addressee).
        product_id: The connected product whose data is requested.
        scope: List of data-category strings the requester wants.
        is_third_party: True if Art. 5 third-party-on-behalf-of-user.
        user_consent_present: Whether the user has consented (Art. 5(1)).
        third_party_purpose: Stated purpose if is_third_party.
        contains_trade_secret: Whether the data set contains TS-marked items.
    """

    user_id: str
    product_id: str
    scope: list[str] = field(default_factory=list)
    is_third_party: bool = False
    user_consent_present: bool = True
    third_party_purpose: str = ""
    contains_trade_secret: bool = False


@dataclass(frozen=True)
class AccessDecision:
    """The decision the endpoint emits, with verbatim regulatory citation."""

    kind: DecisionKind
    clause_id: str
    clause_text: str
    granted_scope: list[str]
    rejected_scope: list[str]
    rationale: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind.value,
            "clause_id": self.clause_id,
            "clause_text": self.clause_text,
            "granted_scope": list(self.granted_scope),
            "rejected_scope": list(self.rejected_scope),
            "rationale": self.rationale,
        }


# Indicators that a third-party request comes from a competing-product purpose
# (Art. 5(11) prohibition). Trivial v0.0.1 detection; production deployments
# should plug in a real screen.
_COMPETITOR_KEYWORDS = ("competing-product", "clone-product", "reverse-engineer")


def evaluate_request(req: AccessRequest) -> AccessDecision:
    """Evaluate an access request and emit the decision + verbatim citation."""
    # Third-party path: Art. 5 governs.
    if req.is_third_party:
        if not req.user_consent_present:
            clause_id, clause_text = _CLAUSE_REJECT_NO_CONSENT
            return AccessDecision(
                kind=DecisionKind.REJECT,
                clause_id=clause_id,
                clause_text=clause_text,
                granted_scope=[],
                rejected_scope=list(req.scope),
                rationale=(
                    "Third-party access requires user consent under Art. 5(1). "
                    "user_consent_present=False on this request."
                ),
            )
        purpose_lc = req.third_party_purpose.lower()
        if any(kw in purpose_lc for kw in _COMPETITOR_KEYWORDS):
            clause_id, clause_text = _CLAUSE_REJECT_COMPETITOR
            return AccessDecision(
                kind=DecisionKind.REJECT,
                clause_id=clause_id,
                clause_text=clause_text,
                granted_scope=[],
                rejected_scope=list(req.scope),
                rationale=(
                    "Stated purpose contains a competing-product indicator "
                    "prohibited by Art. 5(11)."
                ),
            )

    # Trade-secret path: Art. 4(6) limits without prior agreement.
    if req.contains_trade_secret:
        clause_id, clause_text = _CLAUSE_LIMIT_TRADE_SECRET
        non_ts_scope = [s for s in req.scope if not s.startswith("ts:")]
        ts_scope = [s for s in req.scope if s.startswith("ts:")]
        return AccessDecision(
            kind=DecisionKind.LIMIT,
            clause_id=clause_id,
            clause_text=clause_text,
            granted_scope=non_ts_scope,
            rejected_scope=ts_scope,
            rationale=(
                "Trade-secret-marked items withheld pending an Art. 4(6) "
                "agreement on confidentiality measures. Non-TS scope granted."
            ),
        )

    # Default grant under Art. 4(1).
    clause_id, clause_text = _CLAUSE_GRANT_USER_RIGHT
    return AccessDecision(
        kind=DecisionKind.GRANT,
        clause_id=clause_id,
        clause_text=clause_text,
        granted_scope=list(req.scope),
        rejected_scope=[],
        rationale="User-access right under Art. 4(1) granted.",
    )
