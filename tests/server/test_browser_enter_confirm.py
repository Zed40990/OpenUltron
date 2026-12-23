"""Enter in Ultron's own browser asks where it could send, like a click does."""

import os
import shutil

import pytest

from ultron.server import browser_control as b

sync_api = pytest.importorskip("playwright.sync_api")

PAGE = """<title>t</title><script>window.sent = []</script>
<form onsubmit="sent.push('form'); return false">
<label>Email address <input name=mail></label><input type=submit value=Envoyer></form>
<form onsubmit="sent.push('search'); return false">
<input type=search aria-label="Site">
<input placeholder="Rechercher un produit"><button>OK</button></form>
<div contenteditable aria-label="Message"
 onkeydown="if(event.key=='Enter')sent.push('chat')">x</div>
<button onclick="sent.push('del')">Supprimer</button>
<button onclick="sent.push('menu')">Menu</button>
<button id=icon onclick="sent.push('icon')"></button>
<iframe srcdoc="<input id=i autofocus>"></iframe>"""


@pytest.fixture(scope="module")
def page():
    chrome = shutil.which("google-chrome") or shutil.which("chromium")
    with sync_api.sync_playwright() as p:
        try:
            browser = p.chromium.launch(
                executable_path=chrome,
                args=["--no-sandbox"] if getattr(os, "geteuid", int)() == 0 else [],
            )
        except Exception as exc:  # noqa: BLE001
            pytest.skip(f"no browser here: {exc}")
        yield browser.new_page()
        browser.close()


@pytest.fixture
def ultron(page, monkeypatch):
    page.set_content(PAGE)

    class W:
        def _page(self):
            return page

        def call(self, fn, timeout=60):
            return fn(self)

    monkeypatch.setattr(b, "_w", W)
    return lambda name, **args: b.run(name, args, "")


def _sent(page):
    return page.evaluate("window.sent")


def test_type_and_enter_in_a_form_asks_then_sends(page, ultron):
    got = ultron("browser_type", field="Email address", text="a@b.fr", press_enter=True)
    assert "I typed into" in got["confirm"] and _sent(page) == []
    assert b.execute(got["action"], got["args"]) == "Pressed Enter."
    assert _sent(page) == ["form"]


@pytest.mark.parametrize("field", ["Site", "Rechercher un produit"])
def test_search_box_does_not_ask(page, ultron, field):
    got = ultron("browser_type", field=field, text="x", press_enter=True)
    assert isinstance(got, str) and _sent(page) == ["search"]


@pytest.mark.parametrize(
    "css, key", [("[contenteditable]", "enter"), ("text=Supprimer", "enter"),
                 ("text=Supprimer", "space"), ("#icon", "enter"), ("iframe", "enter"),
                 ("[name=mail]", "enter")],
)  # fmt: skip
def test_key_asks(page, ultron, css, key):
    page.locator(css).first.focus()
    assert "confirm" in ultron("browser_key", key=key) and _sent(page) == []


def test_harmless_keys_do_not_ask(page, ultron):
    page.locator("text=Menu").focus()
    assert ultron("browser_key", key="enter") == "Pressed Enter."
    assert _sent(page) == ["menu"]
    page.locator("[name=mail]").focus()
    assert ultron("browser_key", key="space") == "Pressed Space."


def test_yes_does_not_follow_the_focus_elsewhere(page, ultron):
    page.locator("[name=mail]").focus()
    got = ultron("browser_key", key="enter")
    page.locator("text=Supprimer").focus()
    assert "page changed" in b.execute(got["action"], got["args"])
    assert _sent(page) == []


def test_part_of_a_risky_name_still_asks(page, ultron):
    assert "Supprimer" in ultron("browser_click", text="Suppr")["confirm"]
    assert "Envoyer" in ultron("browser_click", text="Envoy")["confirm"]
    assert _sent(page) == []
    assert "Clicked" in ultron("browser_click", text="Menu")
