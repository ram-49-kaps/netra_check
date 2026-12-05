"""Parity with the training notebook (requirement 1).

Put the 5 sample images in tests/fixtures/samples/ and the notebook outputs in
tests/fixtures/expected.json, format:

  [{"file": "img1.jpg", "risk": 0.87, "grade_probabilities": [p0,p1,p2,p3,p4], "referable": true}, ...]
"""
import json
from pathlib import Path

import pytest

from tests.conftest import post

FIX = Path(__file__).parent / "fixtures"
EXPECTED = FIX / "expected.json"
TOL = 1e-3            # fixtures are fp32; notebook ran fp16 autocast
CUTOFF = 0.416
DECISION_BAND = 1e-3  # referral may differ only if risk is this close to the cutoff

cases = json.loads(EXPECTED.read_text()) if EXPECTED.exists() else []


@pytest.mark.skipif(not cases, reason="tests/fixtures/expected.json not provided yet")
@pytest.mark.parametrize("case", cases, ids=[c["file"] for c in cases])
def test_matches_notebook(client, case):
    path = FIX / "samples" / case["file"]
    ctype = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"
    r = post(client, path.read_bytes(), name=path.name, ctype=ctype, heatmap="false")
    assert r.status_code == 200, r.text
    j = r.json()
    assert abs(j["risk"] - case["risk"]) <= TOL
    for got, want in zip(j["grade_probabilities"], case["grade_probabilities"]):
        assert abs(got - want) <= TOL
    if abs(case["risk"] - CUTOFF) >= DECISION_BAND:
        assert j["referable"] == case["referable"]
