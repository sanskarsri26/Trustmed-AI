"""Versioned claim-level evidence strength and development-only calibration."""

import hashlib
import json
from datetime import UTC, datetime
from math import exp, log
from statistics import mean
from typing import Annotated, Literal

import numpy as np
from pydantic import Field, model_validator

from trustmed.schemas.common import Contract, Identifier
from trustmed.schemas.grounding import GroundingRequest, VerifiedClaim

Unit = Annotated[float, Field(ge=0, le=1)]
RUBRIC = {
    "version": "claim-strength-v1",
    "weights": {
        "R": 0.20,
        "Q": 0.20,
        "A": 0.15,
        "T": 0.10,
        "L": 0.10,
        "C": 0.15,
        "E": 0.10,
        "F": -0.20,
    },
    "aliases": {
        "medlineplus": "medlineplus",
        "cdc": "cdc",
        "centersfordiseasecontrolandprevention": "cdc",
        "dailymed": "dailymed",
    },
    "reputation": {"medlineplus": 0.95, "cdc": 0.95, "dailymed": 0.95},
    "unknown_reputation": 0.5,
    "missing_date": 0.5,
    "recency_years": 10,
    "independent_families": 3,
    "rule_saturation": 2,
    "quality": {"SUPPORTED": 1.0, "PARTIALLY_SUPPORTED": 0.5},
    "coverage": {"SUPPORTED": 1.0, "PARTIALLY_SUPPORTED": 0.5},
    "relevance": "reciprocal-final-rank",
    "contradiction": "explicit-comparable-conflict-in-cited-evidence",
}
CONFIG_HASH = hashlib.sha256(json.dumps(RUBRIC, sort_keys=True).encode()).hexdigest()


class ClaimFactors(Contract):
    R: Unit
    Q: Unit
    A: Unit
    T: Unit
    L: Unit
    C: Unit
    E: Unit
    F: Unit

    def raw_score(self):
        values = self.model_dump()
        return min(
            1.0, max(0.0, sum(weight * values[key] for key, weight in RUBRIC["weights"].items()))
        )


class EvaluationCalibrationRecord(Contract):
    query_id: Identifier | None = None
    claim_id: Identifier
    raw_z: Unit
    support_label: Literal[0, 1]
    split: Literal["development", "validation", "test"]


class CalibrationRecord(EvaluationCalibrationRecord):
    split: Literal["development"]


def calibration_diagnostics(calibration, records):
    rows = list(records)
    if not rows:
        raise ValueError("Calibration diagnostics require at least one reviewed claim")
    predictions = [(calibration.apply(row.raw_z), row.support_label) for row in rows]
    bins = [[] for _ in range(5)]
    for probability, label in predictions:
        bins[min(4, int(probability * 5))].append((probability, label))
    return {
        "sample_count": len(rows),
        "positive_count": sum(row.support_label for row in rows),
        "negative_count": sum(1 - row.support_label for row in rows),
        "input_fingerprint": hashlib.sha256(
            json.dumps(
                [
                    row.model_dump()
                    for row in sorted(rows, key=lambda r: (r.query_id or "", r.claim_id))
                ],
                sort_keys=True,
            ).encode()
        ).hexdigest(),
        "brier_score": mean((probability - label) ** 2 for probability, label in predictions),
        "log_loss": mean(
            -log(max(1e-15, probability if label else 1 - probability))
            for probability, label in predictions
        ),
        "mean_predicted_support": mean(probability for probability, _ in predictions),
        "actual_support_rate": mean(label for _, label in predictions),
        "bins": [
            {
                "lower": index / 5,
                "upper": (index + 1) / 5,
                "count": len(group),
                "predicted_support": mean(p for p, _ in group),
                "support_rate": mean(label for _, label in group),
            }
            for index, group in enumerate(bins)
            if group
        ],
    }


class Calibration(Contract):
    version: Literal["logistic-v1"] = "logistic-v1"
    development_fingerprint: str = Field(pattern=r"^[0-9a-f]{64}$")
    sample_count: int = Field(ge=2)
    slope: float = Field(ge=0)
    intercept: float
    fitted_at: datetime
    config_hash: str = CONFIG_HASH
    formula_version: Literal["claim-strength-v1"] = "claim-strength-v1"
    scale: Literal["0-10"] = "0-10"
    solver: Literal["newton-l2-v1"] = "newton-l2-v1"
    positive_count: int | None = Field(default=None, ge=1)
    negative_count: int | None = Field(default=None, ge=1)

    @model_validator(mode="after")
    def check_rubric(self):
        if self.config_hash != CONFIG_HASH:
            raise ValueError("Calibration was fitted with a different scoring rubric")
        if (self.positive_count is not None or self.negative_count is not None) and (
            (self.positive_count or 0) + (self.negative_count or 0) != self.sample_count
            or self.positive_count is None
            or self.negative_count is None
        ):
            raise ValueError("Calibration label counts do not match its sample count")
        return self

    @classmethod
    def fit(cls, records):
        rows = sorted(
            (CalibrationRecord.model_validate(row) for row in records),
            key=lambda row: (row.query_id or "", row.claim_id),
        )
        labels = [row.support_label for row in rows]
        if set(labels) != {0, 1} or len({(row.query_id, row.claim_id) for row in rows}) != len(
            rows
        ):
            raise ValueError("Calibration requires unique development claims and both labels")
        design = np.array([[1.0, row.raw_z] for row in rows])
        intercept = log(sum(labels) / (len(labels) - sum(labels)))
        parameters = np.array([intercept, 0.0])
        # Fit regularized logistic regression with an unpenalized intercept.
        penalty = np.diag([0.0, 1.0])
        for _ in range(100):
            probabilities = 1 / (1 + np.exp(-np.clip(design @ parameters, -50, 50)))
            gradient = design.T @ (probabilities - labels) + penalty @ parameters
            curvature = probabilities * (1 - probabilities)
            hessian = design.T @ (design * curvature[:, None]) + penalty
            step = np.linalg.solve(hessian, gradient)
            parameters -= step
            if np.max(np.abs(step)) < 1e-9:
                break
        else:
            raise ValueError("Logistic calibration did not converge")
        if parameters[1] < 0:
            raise ValueError("Development labels imply decreasing support with stronger evidence")
        fingerprint = json.dumps([row.model_dump() for row in rows], sort_keys=True)
        return cls(
            development_fingerprint=hashlib.sha256(fingerprint.encode()).hexdigest(),
            sample_count=len(rows),
            slope=float(parameters[1]),
            intercept=float(parameters[0]),
            fitted_at=datetime.now(UTC),
            positive_count=sum(labels),
            negative_count=len(labels) - sum(labels),
        )

    def apply(self, raw_z):
        if not 0 <= raw_z <= 1:
            raise ValueError("Raw score must be in [0, 1]")
        logit = self.slope * raw_z + self.intercept
        odds = exp(-abs(logit))
        return 1 / (1 + odds) if logit >= 0 else odds / (1 + odds)

    def save(self, path):
        path.write_text(self.model_dump_json(indent=2) + "\n", encoding="utf-8")

    @classmethod
    def load(cls, path):
        return cls.model_validate_json(path.read_text(encoding="utf-8"))


class ClaimTrustScore(Contract):
    claim_id: Identifier
    factors: ClaimFactors
    raw_z: Unit
    calibrated_score: Unit | None
    supporting_evidence_ids: list[str]
    contradictory_evidence_ids: list[str]
    contradiction_assessment: Literal["ASSESSED", "NOT_ASSESSED"]


class AnswerTrustScore(Contract):
    score_0_10: float | None = Field(ge=0, le=10)
    status: Literal["NO_FACTUAL_CLAIMS", "NOT_APPLICABLE", "CALIBRATION_PENDING", "CALIBRATED"]
    factual_claim_count: int
    unsupported_claim_count: int
    claim_scores: list[ClaimTrustScore]
    calculation_version: str = RUBRIC["version"]
    config_hash: str = CONFIG_HASH
    calibration_version: str | None


def source_family(source_name):
    key = "".join(char for char in source_name.casefold() if char.isalnum())
    return RUBRIC["aliases"].get(key, key)


def score_claims(request: GroundingRequest, verified: list[VerifiedClaim], calibration=None):
    evidence = {item.evidence_id: item for item in request.evidence}
    scores = []
    for result in verified:
        supporting = [evidence[key] for key in result.verified_evidence_ids]
        families = {source_family(item.passage.source_name) for item in supporting}
        documents = {item.passage.document_id for item in supporting}
        recency = []
        for item in supporting:
            published = item.passage.published_at
            age = (request.as_of - published.date()).days if published else -1
            recency.append(
                max(0, 1 - age / (365.25 * RUBRIC["recency_years"]))
                if age >= 0
                else RUBRIC["missing_date"]
            )
        rules = len(set(result.verified_rule_ids))
        factors = ClaimFactors(
            R=mean(
                RUBRIC["reputation"].get(family, RUBRIC["unknown_reputation"])
                for family in families
            )
            if families
            else 0,
            Q=RUBRIC["quality"].get(result.state, 0) if supporting else 0,
            A=min(1, min(len(families), len(documents)) / RUBRIC["independent_families"]),
            T=mean(recency) if recency else 0,
            L=max((1 / item.rank for item in supporting), default=0),
            C=RUBRIC["coverage"].get(result.state, 0) if supporting else 0,
            E=rules / (rules + RUBRIC["rule_saturation"]),
            F=float(bool(result.contradictory_evidence_ids)),
        )
        raw_z = factors.raw_score()
        scores.append(
            ClaimTrustScore(
                claim_id=result.claim.claim_id,
                factors=factors,
                raw_z=raw_z,
                calibrated_score=calibration.apply(raw_z) if calibration else None,
                supporting_evidence_ids=result.verified_evidence_ids,
                contradictory_evidence_ids=result.contradictory_evidence_ids,
                contradiction_assessment="ASSESSED"
                if result.contradictory_evidence_ids
                else "NOT_ASSESSED",
            )
        )
    status = "NO_FACTUAL_CLAIMS"
    score = None
    if scores:
        status = "CALIBRATION_PENDING"
        if calibration:
            status = "CALIBRATED"
            score = 10 * mean(calibration.apply(row.raw_z) for row in scores)
    return AnswerTrustScore(
        score_0_10=score,
        status=status,
        factual_claim_count=len(scores),
        unsupported_claim_count=sum(row.state != "SUPPORTED" for row in verified),
        claim_scores=scores,
        calibration_version=calibration.version if calibration else None,
    )
