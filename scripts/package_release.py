"""Package application and release evidence without local data or credentials."""

import argparse
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZIP_DEFLATED, ZipFile


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = "ABO_SETTA_INTELLIGENCE_360_V3"
DOCS = ('API_CONTRACTS.md', 'ARCHITECTURE.md', 'CLIENT_DEMO_GUIDE.md', 'DATA_DICTIONARY.md', 'DATA_LINEAGE.md', 'DATA_QUALITY_RULES.md', 'DEPLOYMENT_GUIDE.md', 'FRONTEND_DESIGN_SYSTEM.md', 'KNOWN_LIMITATIONS.md', 'KPI_DEFINITIONS.md', 'SECURITY_REPORT.md', 'WAREHOUSE_SCHEMA.md')


def members():
    files = {
        ROOT / relative for relative in (
            ".env.example", ".gitignore", "README.md", "requirements.txt", "requirements.lock",
            "SETUP.ps1", "SETUP_WINDOWS.ps1", "START_APPLICATION.cmd", "STOP_APPLICATION.cmd",
            "RUN_DATA_PIPELINE.cmd", "RUN_TESTS.cmd", "data/README.md",
            "frontend/package.json", "warehouse/schema.sql", "warehouse/README.md",
        )
    }
    for directory, suffixes in (
        ("backend", {".py"}), ("scripts", {".py", ".mjs"}), ("tests", {".py"}),
        ("frontend/scripts", {".mjs"}), ("frontend/src", {".js", ".ts", ".css", ".html", ".svg", ".webp", ".png"}),
        ("frontend/dist", {".js", ".ts", ".css", ".html", ".svg", ".webp", ".png"}),
        ("docs/screenshots", {".png"}),
    ):
        files.update(path for path in (ROOT / directory).glob("*") if path.is_file() and path.suffix in suffixes)
    files.update(ROOT / "docs" / name for name in DOCS)
    for source in files:
        if not source.is_file():
            raise FileNotFoundError(source.relative_to(ROOT))
        if source.parent == ROOT / "frontend" / "src":
            compiled = ROOT / "frontend" / "dist" / source.name
            if source.read_bytes() != compiled.read_bytes():
                raise ValueError(f"Rebuild the frontend asset {source.name}.")
    return sorted(files)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=ROOT / f"{PACKAGE}.zip")
    args = parser.parse_args()
    sources = members()
    with NamedTemporaryFile(suffix=".zip", dir=args.output.parent, delete=False) as handle:
        temporary = Path(handle.name)
    try:
        with ZipFile(temporary, "w", ZIP_DEFLATED, compresslevel=8) as archive:
            for source in sources:
                archive.write(source, f"{PACKAGE}/{source.relative_to(ROOT).as_posix()}")
        with ZipFile(temporary) as archive:
            if archive.testzip() is not None or len(archive.namelist()) != len(sources):
                raise RuntimeError("Archive integrity check failed.")
        temporary.replace(args.output)
    finally:
        temporary.unlink(missing_ok=True)
    print(f"{args.output} {len(sources)} {sha256(args.output.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    main()
