"""Create two release ZIPs from the source allowlist and the compiled runtime."""

import sys
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parent
TOP = [
    "README.md",
    "README.en.md",
    "LICENSE",
    "NOTICE.md",
    "build.py",
    "mirage.py",
    "release.py",
    "install.cmd",
    "uninstall.cmd",
    ".gitattributes",
    ".gitignore",
]
ALLOWED = {
    ".md",
    ".txt",
    ".json",
    ".py",
    ".pyw",
    ".png",
    ".svg",
    ".sublime-menu",
    ".sublime-commands",
    ".sublime-theme",
    ".sublime-color-scheme",
}


def main():
    out = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / "build"
    runtime = out / "dist/Mirage"
    if not (runtime / "Mirage.exe").is_file():
        raise SystemExit("Run build.py first")
    if (runtime / "_internal/controls.pyw").read_bytes() != (
        ROOT / "preset/CompactFrameSupport/controls.pyw"
    ).read_bytes():
        raise SystemExit("Rebuild after changing the window helper.")
    assets = [ROOT / name for name in TOP]
    for directory in ["docs", "config", "notices", "preset", "tests"]:
        assets.extend(
            sorted(p for p in (ROOT / directory).rglob("*") if p.is_file() and p.suffix in ALLOWED)
        )
    lines = []
    for edition in ["Source", "Windows-x64"]:
        path = out / ("Sublime-Mirage-" + edition + ".zip")
        with ZipFile(path, "w", ZIP_DEFLATED, compresslevel=9) as z:
            for item in assets:
                z.write(item, Path("Sublime-Mirage") / item.relative_to(ROOT))
            if edition == "Windows-x64":
                for f in sorted(runtime.rglob("*")):
                    if f.is_file():
                        z.write(f, Path("Sublime-Mirage/runtime") / f.relative_to(runtime))
        with ZipFile(path) as z:
            bad = z.testzip()
            if bad:
                raise ValueError(bad)
        lines.append(sha256(path.read_bytes()).hexdigest() + "  " + path.name)
    (out / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n", encoding="ascii")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
