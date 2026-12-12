"""Check runtime code, research inputs and public files against their published digests."""

import hashlib
import json
from argparse import ArgumentParser
from pathlib import Path

APP = Path(__file__).resolve().parent.parent / ""
RELEASE = APP / "public" / "studies" / "release.json"
DIRECTORIES = ["app", "src", "public", "build", "schemas"]
CONFIGS = ["vite.config.ts", "index.html", "tsconfig.json", "package-lock.json"]
PROJECT = "https://github.com/limingrui679-design/ClaimTrace"
URL = "https://claimtrace-audit.limingrui2.chatgpt.site"
BASELINE = "032e5f542da5428c889f5372aea288537dc0f2d8"


def inventory():
    """Hash the public build inputs. Skip the self-referential manifest and OS metadata."""
    paths = [
        p
        for directory in DIRECTORIES
        for p in (APP / directory).rglob("*")
        if p.is_file()
        and not p.name.startswith(".")
        and p != RELEASE
        and "node_modules" not in p.parts
        and "__pycache__" not in p.parts
    ]
    paths.extend(APP / file for file in CONFIGS)
    result = {"source": {}, "assets": {}}
    for path in sorted(paths):
        relative = path.relative_to(APP).as_posix()
        kind = "assets" if relative.startswith("public/") else "source"
        result[kind][relative] = hashlib.sha256(path.read_bytes()).hexdigest()
    return {
        "repository": PROJECT,
        "research_revision": BASELINE,
        "demo": URL,
        "algorithm": "SHA-256",
        **result,
    }


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument(
        "--record", action="store_true", help="refresh after reviewing source changes"
    )
    actual = inventory()
    if parser.parse_args().record:
        RELEASE.write_text(json.dumps(actual, indent=2) + "\n", encoding="utf-8")
    expected = json.loads(RELEASE.read_text(encoding="utf-8"))
    if actual != expected:
        problems = []
        for group in ("source", "assets"):
            files = set(actual[group]) | set(expected.get(group, {}))
            problems.extend(
                k for k in files if actual[group].get(k) != expected[group].get(k)
            )
        raise SystemExit(f"Unexpected release contents or metadata: {sorted(problems)}")
    print(
        f"Verified {len(actual['source'])} runtime inputs and {len(actual['assets'])} public files."
    )


if __name__ == "__main__":
    main()
