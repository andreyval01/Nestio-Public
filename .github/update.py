"""Publish only the stable version, Russian release notes and APK digest."""
import re
import urllib.request
import json
from pathlib import Path


def release(name, folder):
    base = "https://lk.nestio.ru/downloads/android/" + folder
    with urllib.request.urlopen(base + "manifest.json", timeout=30) as response:
        if response.url != base + "manifest.json":
            raise ValueError("Unexpected manifest redirect")
        data = json.loads(response.read(256000))
    version, code, digest = data["versionName"], data["versionCode"], data["sha256"]
    if (data["channel"] != "direct-stable"
            or not re.fullmatch(r"[0-9]+(?:\.[0-9]+){2}", version)
            or type(code) is not int or code < 1
            or not re.fullmatch("[a-f0-9]{64}", digest)
            or not re.fullmatch(re.escape(base) + r"[A-Za-z0-9_.-]+\.apk", data["apkUrl"])):
        raise ValueError("Unexpected stable metadata")
    notes = data["releaseNotes"]["ru"].strip()
    if not notes or len(notes) > 16000:
        raise ValueError("Invalid release notes")
    # Escape Markdown and HTML in the public plain-text notes.
    lines = [re.sub(r"([\\`*_<>\[\]~|])", r"\\\1", line.strip().removeprefix("- "))
             for line in notes.splitlines() if line.strip()]
    title = f"### {name} {version} · сборка {code}"
    return title + "\n\n- " + "\n- ".join(lines) + f"\n\nSHA-256 `{digest}`"


def update():
    blocks = [release("Nestio", ""), release("Nestio Chat", "chat-webview/")]
    readme, log = Path("README.md"), Path("CHANGELOG.md")
    before, rest = readme.read_text(encoding="utf-8").split("<!-- stable -->")
    _, after = rest.split("<!-- /stable -->")
    current = "## Что нового\n\n" + "\n\n".join(blocks)
    header = "# История обновлений\n\n"
    history = log.read_text(encoding="utf-8") if log.exists() else header
    if not history.startswith(header):
        raise ValueError("Unexpected changelog")
    fresh = [b for b in blocks if b.splitlines()[0] not in history.splitlines()]
    if fresh:
        log.write_text((header + "\n\n".join(fresh) + "\n\n" + history[len(header):].lstrip()).rstrip() + "\n",
                       encoding="utf-8")
    readme.write_text(before + "<!-- stable -->\n" + current + "\n<!-- /stable -->" + after,
                      encoding="utf-8")


if __name__ == "__main__":
    update()
