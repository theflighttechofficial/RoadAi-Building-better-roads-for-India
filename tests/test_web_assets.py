"""Static checks on the web app: translations, design tokens, PWA files, page structure."""

from __future__ import annotations

import json
import re

import pytest

from bumpahead import config

WEB = config.WEB_DIR
PAGES = ["index.html", "ride.html", "map.html", "replay.html"]


def i18n_tables() -> dict[str, dict[str, str]]:
    """Parse the en / ta tables out of web/js/i18n.js (keys and whether each line is marked)."""
    src = (WEB / "js" / "i18n.js").read_text(encoding="utf-8")
    tables: dict[str, dict[str, str]] = {}
    current = None
    for line in src.splitlines():
        m = re.match(r"\s{2}(en|ta): \{", line)
        if m:
            current = m.group(1)
            tables[current] = {}
            continue
        m = re.match(r'\s+"([\w.]+)": (".*?"),(.*)$', line)
        if current and m:
            tables[current][m.group(1)] = line
    return tables


def test_both_languages_have_the_same_keys():
    t = i18n_tables()
    assert set(t["en"]) == set(t["ta"])
    assert len(t["en"]) > 100


def test_tamil_strings_are_marked_for_review():
    """Every Tamil line that contains Tamil script carries TODO(ta-review) until checked."""
    for key, line in i18n_tables()["ta"].items():
        if re.search(r"[஀-௿]", line):
            assert "TODO(ta-review)" in line, key


@pytest.mark.parametrize("page", PAGES)
def test_page_has_language_toggle_and_keys_exist(page):
    html = (WEB / page).read_text(encoding="utf-8")
    assert 'data-lang="en"' in html and 'data-lang="ta"' in html
    keys = set(i18n_tables()["en"])
    for key in re.findall(r'data-i18n="([\w.]+)"', html):
        assert key in keys, f"{page}: missing i18n key {key}"
    assert 'name="viewport"' in html
    assert "css/tokens.css" in html


def test_js_translation_keys_exist():
    keys = set(i18n_tables()["en"])
    for path in [*WEB.glob("*.html"), *(WEB / "js").glob("*.js")]:
        if path.name == "i18n.js":
            continue
        for key in re.findall(r'\bt\("([\w.]+)"', path.read_text(encoding="utf-8")):
            assert key in keys, f"{path.name}: missing i18n key {key}"


def test_warning_mirror_is_assertive():
    for page in ("ride.html", "replay.html"):
        html = (WEB / page).read_text(encoding="utf-8")
        assert 'aria-live="assertive"' in html


def test_ride_screen_targets_are_large():
    html = (WEB / "ride.html").read_text(encoding="utf-8")
    # Three marker buttons, each at least 25 % of the screen height, at the bottom.
    assert re.search(r"\.mk \{[^}]*min-height: 25dvh", html)
    assert re.search(r"#marks \{[^}]*margin-top: auto", html)
    buttons = re.findall(r'class="btn mk[^"]*" data-type="(pothole|speed_breaker|other)"', html)
    assert len(buttons) == 3
    assert 'id="heard"' in html and "HEARD_WINDOW_S" in html
    tokens = (WEB / "css" / "tokens.css").read_text(encoding="utf-8")
    assert "--touch-ride: 64px" in tokens
    assert "--fs-xl: 1.75rem" in tokens  # 28 px status text


def test_ride_never_uploads_track_or_motion_at_rider_level():
    html = (WEB / "ride.html").read_text(encoding="utf-8")
    assert 'if (kind === "track" && !trial())' in html
    assert "ride.motion.length && trial()" in html
    # D19: the consent screen preselects config.CONSENT_DEFAULT ("trial" during the field trial);
    # the rider still confirms on the screen, and the upload guards above still apply.
    assert 'name="consent" value="trial" checked' in html
    assert "cfg.CONSENT_DEFAULT" in html
    from bumpahead import config

    assert config.CONSENT_DEFAULT in config.CONSENT_LEVELS


def test_manifest_icons_exist():
    m = json.loads((WEB / "manifest.webmanifest").read_text(encoding="utf-8"))
    purposes = {i["purpose"] for i in m["icons"]}
    assert {"any", "maskable"} <= purposes
    for icon in m["icons"]:
        assert (WEB / icon["src"].lstrip("/")).exists(), icon["src"]


def test_fonts_are_vendored_with_licences():
    fonts = WEB / "vendor" / "fonts"
    assert len(list(fonts.glob("*.woff2"))) == 4
    assert len(list(fonts.glob("OFL-*.txt"))) == 2
    credits = (config.ROOT_DIR / "CREDITS.md").read_text(encoding="utf-8")
    assert "Atkinson Hyperlegible" in credits and "Noto Sans Tamil" in credits


def test_service_worker_shell_files_exist():
    sw = (WEB / "sw.js").read_text(encoding="utf-8")
    shell = re.search(r"const SHELL = \[(.*?)\];", sw, re.S).group(1)
    for path in re.findall(r'"(/[^"]*)"', shell):
        if path == "/":
            continue
        assert (WEB / path.lstrip("/")).exists(), path


def test_icon_sprite_has_every_used_icon():
    sprite = (WEB / "icons.svg").read_text(encoding="utf-8")
    ids = set(re.findall(r'<symbol id="i-([\w-]+)"', sprite))
    for path in [*WEB.glob("*.html"), *(WEB / "js").glob("*.js")]:
        src = path.read_text(encoding="utf-8")
        used = set(re.findall(r"icons\.svg#i-([\w-]+)", src))
        used |= set(re.findall(r'\bicon\("([\w-]+)"', src))
        assert used <= ids, f"{path.name}: {used - ids}"
