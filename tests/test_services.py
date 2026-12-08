from types import SimpleNamespace

from app.services import render_plantuml, validate_diagram


def lifeline(identifier: int, name: str, position: int = 0):
    return SimpleNamespace(id=identifier, name=name, kind="participant", position=position)


def message(
    seq: int,
    source: int,
    target: int,
    kind: str = "sync",
    text: str = "call",
    condition: str | None = None,
):
    return SimpleNamespace(
        seq=seq,
        source_lifeline_id=source,
        target_lifeline_id=target,
        kind=kind,
        text=text,
        condition=condition,
    )


def codes(issues):
    return {issue.code for issue in issues}


def test_validate_ok():
    issues = validate_diagram(
        [lifeline(1, "A"), lifeline(2, "B")],
        [message(1, 1, 2), message(2, 2, 1, kind="return")],
    )
    assert issues == []


def test_validate_no_lifelines():
    issues = validate_diagram([], [])
    assert len(issues) == 1
    assert issues[0].code == "NO_LIFELINES"


def test_validate_duplicate_names():
    issues = validate_diagram([lifeline(1, "A"), lifeline(2, "A")], [])
    assert "DUPLICATE_LIFELINE" in codes(issues)


def test_validate_self_and_order():
    issues = validate_diagram(
        [lifeline(1, "A"), lifeline(2, "B")],
        [message(1, 1, 1), message(3, 1, 2)],
    )
    found = codes(issues)
    assert "SELF_MESSAGE" in found
    assert "ORDER_GAP" in found


def test_validate_no_returns():
    issues = validate_diagram(
        [lifeline(1, "A"), lifeline(2, "B")],
        [message(1, 1, 2)],
    )
    assert "NO_RETURNS" in codes(issues)


def test_render_plantuml():
    diagram = SimpleNamespace(title="Flow")
    text = render_plantuml(
        diagram,
        [lifeline(1, "A"), lifeline(2, "B", position=1)],
        [message(1, 1, 2, text="hello")],
    )
    assert "@startuml" in text
    assert 'participant "A" as L1' in text
    assert "L1 -> L2: hello" in text


def test_render_skips_dangling():
    diagram = SimpleNamespace(title="Flow")
    text = render_plantuml(
        diagram,
        [lifeline(1, "A")],
        [message(1, 1, 99, text="lost")],
    )
    assert "lost" not in text
    assert text.rstrip().endswith("@enduml")
