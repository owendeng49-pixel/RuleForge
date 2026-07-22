from __future__ import annotations

import subprocess
from html.parser import HTMLParser
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class ContractParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.inline_handlers = []
        self.dialogs = 0
        self.aria_live = 0

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if "id" in attributes:
            self.ids.add(attributes["id"])
        if tag == "dialog":
            self.dialogs += 1
        if "aria-live" in attributes:
            self.aria_live += 1
        self.inline_handlers.extend(name for name, _ in attrs if name.startswith("on"))


def test_html_accessibility_contract():
    parser = ContractParser()
    parser.feed((ROOT / "app/templates/index.html").read_text())
    assert {"workspace", "toast-region", "tabs", "project-dialog"}.issubset(parser.ids)
    assert parser.dialogs >= 4
    assert parser.aria_live >= 2
    assert parser.inline_handlers == []


def test_javascript_syntax():
    result = subprocess.run(["node", "--check", str(ROOT / "app/static/js/app.js")], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


def test_css_supports_focus_and_reduced_motion():
    css = (ROOT / "app/static/css/styles.css").read_text()
    assert ":focus-visible" in css
    assert "prefers-reduced-motion" in css
    assert "color-scheme" in css
