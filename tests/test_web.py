from pathlib import Path

STATIC = Path(__file__).parents[1] / "src" / "tintrunk" / "web" / "static"


def test_keyboard_shortcuts_are_wired_up() -> None:
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    script = (STATIC / "app.js").read_text(encoding="utf-8")
    style = (STATIC / "style.css").read_text(encoding="utf-8")

    assert 'id="shortcuts"' in html
    assert "Keyboard shortcuts" in html
    for key in ('"/"', '"?"', '"ArrowDown"', '"ArrowUp"', '"Enter"', '"Escape"'):
        assert key in script
    assert "typing(e.target)" in script
    assert "match.tabIndex = 0" in script
    assert 'match.setAttribute("aria-label"' in script
    assert ".result:focus-visible" in style
