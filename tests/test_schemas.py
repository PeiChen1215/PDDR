from pddr.schemas import Evidence, Hypothesis, MatchResult, RepairState


def test_hypothesis_roundtrip():
    h = Hypothesis(id="H1", cwe="CWE-22", source="path", sink="open", confidence=0.8)
    assert h.to_dict()["cwe"] == "CWE-22"
    assert h.to_dict()["confidence"] == 0.8


def test_state_can_hold_objects():
    h = Hypothesis(id="H1", cwe="CWE-79")
    d = Evidence(id="D1", tool="codeql", cwe="CWE-79", verification="static-only")
    m = MatchResult(hypothesis_id="H1", evidence_id="D1", status="exact", score=1.0)
    s = RepairState(state="confirmed", hypothesis=h, evidence=d, match=m)
    assert s.state == "confirmed"
    assert s.match is not None
