"""Checks of the static website, the widget package and the publishing script (no browser needed)."""
import json
import re
import struct
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"


def png_size(path: Path) -> tuple[int, int]:
    data = path.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", f"{path.name} is not a PNG"
    return struct.unpack(">II", data[16:24])


def test_manifest_is_valid_and_icons_have_the_declared_size():
    manifest = json.loads((SITE / "manifest.webmanifest").read_text(encoding="utf-8"))
    assert manifest["display"] == "standalone" and manifest["lang"] == "de"
    assert manifest["start_url"] == "./" and manifest["scope"] == "./"  # works under /wetter-app/ on GitHub Pages
    for icon in manifest["icons"]:
        width, height = map(int, icon["sizes"].split("x"))
        assert png_size(SITE / icon["src"]) == (width, height)
    assert png_size(SITE / "apple-touch-icon.png") == (180, 180)


def test_index_html_only_references_files_that_exist():
    html = (SITE / "index.html").read_text(encoding="utf-8")
    references = re.findall(r'(?:href|src)="([^"#]+)"', html)
    local = [r for r in references if not r.startswith(("http:", "https:", "//"))]
    assert {"style.css", "app.js", "manifest.webmanifest", "apple-touch-icon.png"} <= set(local)
    for name in local:
        assert (SITE / name).exists(), f"index.html references missing file {name}"
    assert 'lang="de"' in html and "viewport-fit=cover" in html


def test_service_worker_precaches_only_existing_files():
    source = (SITE / "sw.js").read_text(encoding="utf-8")
    listed = re.search(r"const FILES = \[(.*?)\];", source, re.S).group(1)
    names = re.findall(r'"([^"]+)"', listed)
    assert "index.html" in names and "app.js" in names
    for name in names:
        assert name == "./" or (SITE / name).exists(), f"sw.js precaches missing file {name}"


def test_site_has_no_tracking_or_third_party_requests():
    for name in ("index.html", "app.js", "sw.js", "style.css"):
        text = (SITE / name).read_text(encoding="utf-8")
        outside = re.findall(r'(?:src|href)="(https?://[^"]+)"', text) if name == "index.html" else []
        assert all("open-meteo.com" in url for url in outside), f"{name}: unexpected external reference {outside}"
        assert "analytics" not in text.lower() and "gtag" not in text.lower()
    assert (SITE / ".nojekyll").exists()  # GitHub Pages must not run Jekyll over the files


def test_widget_script_has_german_texts_and_no_secret():
    widget = (ROOT / "widget" / "Wetter.js").read_text(encoding="utf-8")
    assert "Keine Daten" in widget and "accessoryRectangular" in widget and "accessoryInline" in widget
    assert not re.search(r"(?i)(token|secret|password|apikey)", widget)


def test_publish_script_puts_site_widget_and_evaluation_next_to_the_weather_files(tmp_path):
    work = tmp_path / "work"
    (work / "scripts").mkdir(parents=True)
    (work / "widget").mkdir()
    (work / "data" / "evaluation").mkdir(parents=True)
    (work / "live" / "wien").mkdir(parents=True)
    for source, target in [
        (ROOT / "scripts" / "publish_live.sh", work / "scripts" / "publish_live.sh"),
        (ROOT / "widget" / "Wetter.js", work / "widget" / "Wetter.js"),
    ]:
        target.write_bytes(source.read_bytes())
    (work / "site").mkdir()
    for path in SITE.iterdir():
        (work / "site" / path.name).write_bytes(path.read_bytes())
    (work / "data" / "evaluation" / "latest.json").write_text('{"results": []}')
    (work / "live" / "wien" / "weather.json").write_text('{"schema": 1}')

    remote = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", str(remote)], check=True)
    env = {"PATH": "/usr/bin:/bin:/usr/local/bin", "PUBLISH_REMOTE": str(remote), "HOME": str(tmp_path)}
    for _ in range(2):  # a second publish must replace, not append
        subprocess.run(["bash", "scripts/publish_live.sh", "live"], cwd=work, env=env, check=True, capture_output=True)

    listing = subprocess.run(["git", "-C", str(remote), "ls-tree", "-r", "--name-only", "live"], capture_output=True, text=True, check=True).stdout.split()
    assert {"index.html", "app.js", "sw.js", "style.css", "manifest.webmanifest", ".nojekyll", "Wetter.js", "evaluation.json", "wien/weather.json"} <= set(listing)
    assert subprocess.run(["git", "-C", str(remote), "rev-list", "--count", "live"], capture_output=True, text=True, check=True).stdout.strip() == "1"
