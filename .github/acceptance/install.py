"""Install one known wheel. README text is data, never a shell command."""
from hashlib import sha256
from importlib import metadata
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
WHEEL = "adaptive_ocr_lite-1.0.0-py3-none-any.whl"
URL = "https://github.com/ErrorCodeEverywhere/adaptive-ocr-lite/releases/download/v1.0.0/" + WHEEL


def published_hash():
    hashes = set()
    for doc in ("README.md", "README.zh-CN.md"):
        text = (ROOT / doc).read_text("utf8")
        links = re.findall(r'pip install "adaptive-ocr-lite\[([^]]+)\] @ ([^"]+)"', text)
        assert sorted(extra for extra, _ in links) == ["desktop", "desktop", "desktop,windows"], doc
        for _, link in links:
            url, sep, digest = link.partition("#sha256=")
            assert url == URL and sep and re.fullmatch("[a-f0-9]{64}", digest), doc
            hashes.add(digest)
    assert len(hashes) == 1, "The six README checksums must agree"
    return hashes.pop()


if __name__ == "__main__":
    if sys.argv[1:] == ["published"]:
        url, digest = URL, published_hash()
    elif sys.argv[1:] == ["local"]:
        wheel = ROOT / "dist" / WHEEL
        url, digest = wheel.as_uri(), sha256(wheel.read_bytes()).hexdigest()
    else:
        raise SystemExit("Select local or published")
    extras = "desktop,windows" if sys.platform == "win32" else "desktop"
    requirement = f"adaptive-ocr-lite[{extras}] @ {url}#sha256={digest}"
    subprocess.run([sys.executable, "-I", "-m", "pip", "install", requirement], check=True)
    dist = metadata.distribution("adaptive-ocr-lite")
    direct = json.loads(dist.read_text("direct_url.json"))
    assert dist.version == "1.0.0" and direct["url"] == url, direct
    info = direct["archive_info"]
    assert info.get("hashes", {}).get("sha256") == digest or info.get("hash") == "sha256=" + digest
    print("Verified", dist.version, sys.argv[1], digest)
