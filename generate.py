"""Update only the channel selected by the release tag."""
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

tag, digest, size, url, installed = sys.argv[1:]
qt = tag.startswith("qt6-")
if not re.fullmatch(r"qt6-\d{4}\.\d{2}\.\d{2}(?:-beta\.\d+)?" if qt else r"\d{4}\.\d{2}\.\d{2}", tag):
    raise ValueError("Unexpected release tag")
version = tag[4:].split("-")[0] if qt else tag
datetime.strptime(version, "%Y.%m.%d")
base = "https://github.com/NikolayMurha/kicad-jlcpcb-importer/releases/download/"
asset = f"KiCAD-PCM-QT-{tag[4:]}.zip" if qt else f"KiCAD-PCM-{tag}.zip"
if url != base + tag + "/" + asset or not re.fullmatch("[0-9a-f]{64}", digest):
    raise ValueError("Invalid package URL or checksum")
packages = Path("packages.json")
repo = Path("repository.json")
data = json.loads(packages.read_text())
index = json.loads(repo.read_text())
identifier = "com.github.nikolaymurha.kicad-jlcpcb-importer" + ("-qt" if qt else "")
package = next((p for p in data["packages"] if p["identifier"] == identifier), None)
if package is None:
    if not qt:
        raise ValueError("Classic entry missing")
    package = json.loads(Path("qt-package.json").read_text())
    assert package["identifier"] == identifier
    data["packages"].append(package)
    with ZipFile("resources.zip", "a") as resources:
        resources.write("qt-icon.png", identifier + "/icon.png")
info = dict(version=version, status="testing", kicad_version="6.0",
            download_sha256=digest, download_size=int(size), download_url=url,
            install_size=int(installed))
if qt or version >= "2026.08.19":
    info.update(runtime="ipc", kicad_version="10.0", platforms=["linux", "macos", "windows"],
                keep_on_update=["^jlcpcb/.*", "^cache/.*"])
versions = package["versions"]
versions[:] = [v for v in versions if v["version"] != version] + [info]
packages.write_text(json.dumps(data, indent=4))
now = datetime.now(timezone.utc)
for key, path in (("packages", packages), ("resources", Path("resources.zip"))):
    checksum = sha256(path.read_bytes()).hexdigest()
    if index[key]["sha256"] != checksum:
        index[key].update(sha256=checksum, update_time_utc=now.strftime("%Y-%m-%d %H:%M:%S"),
                          update_timestamp=int(now.timestamp()))
repo.write_text(json.dumps(index, indent=4))
