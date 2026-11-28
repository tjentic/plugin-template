"""Apply or check the contributor plugins selected by the repository's files."""

import argparse
import hashlib
import os
import shlex
import subprocess
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory, gettempdir

from filelock import FileLock
from tomlkit.exceptions import TOMLKitError

from repo_standards import CLAUDE, CODEX, render_updates, required_entries


def project_paths(root: Path) -> list[str]:
    git = ["git", "-C", str(root)]
    probe = subprocess.run(
        [*git, "rev-parse", "--is-inside-work-tree"], capture_output=True, check=False
    )
    with TemporaryDirectory() as scratch:
        if probe.stdout.strip() != b"true":
            subprocess.run(["git", "init", "-q", "--bare", scratch], check=True)
            git.extend([f"--git-dir={scratch}", f"--work-tree={root}"])
        listing = subprocess.check_output(
            [
                *git,
                "ls-files",
                "-z",
                "--cached",
                "--others",
                "--exclude-standard",
                "--",
                ".",
            ]
        )
    return [
        os.fsdecode(name)
        for name in listing.split(b"\0")
        if name and (root / os.fsdecode(name)).is_file()
    ]


def update(root: Path, catalog: Path | None, selected: list[str], apply: bool) -> bool:
    paths = project_paths(root)
    required = required_entries(paths, catalog, selected)
    if not required:
        print("No standards selected.", file=sys.stderr)
        return True
    plugins = sorted(required[CLAUDE]["enabledPlugins"])
    print("Selected " + ", ".join(plugins), file=sys.stderr)
    existing = {}
    for relative in (CLAUDE, CODEX):
        path = root / relative
        if path.is_symlink() or path.parent.is_symlink():
            raise ValueError(f"Expected repository-owned settings at {path}")
        if path.exists():
            existing[relative] = path.read_text(encoding="utf-8-sig")
    updates = render_updates(required, existing)
    for relative, body in updates.items():
        print(("Updating " if apply else "Update required in ") + relative)
        if apply:
            path = root / relative
            path.parent.mkdir(exist_ok=True)
            with NamedTemporaryFile(dir=path.parent, delete=False) as output:
                temporary = Path(output.name)
                try:
                    output.write(body.encode("utf-8"))
                    output.close()
                    if path.exists():
                        temporary.chmod(path.stat().st_mode)
                    temporary.replace(path)
                finally:
                    temporary.unlink(missing_ok=True)
    return apply or not updates


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("apply", "check"))
    parser.add_argument("root", nargs="?", type=Path, default=Path("."))
    parser.add_argument("--catalog", type=Path, help="TOML policy catalog")
    parser.add_argument(
        "--select",
        action="append",
        default=[],
        help="adopt a catalog entry before its files exist",
    )
    args = parser.parse_args()
    try:
        root = args.root.resolve(strict=True)
        if args.mode == "apply":
            # Concurrent setup runs at this root must preserve each other's selections.
            lock = Path(gettempdir()) / (
                "repo-standards-"
                + hashlib.sha256(os.fsencode(root)).hexdigest()
                + ".lock"
            )
            with FileLock(str(lock), timeout=20):
                update(root, args.catalog, args.select, True)
        elif not update(root, args.catalog, args.select, False):
            print(
                "Run " + shlex.join(["repo-standards", "apply", *sys.argv[2:]]),
                file=sys.stderr,
            )
            return 1
    except (
        ValueError,
        TypeError,
        OSError,
        TOMLKitError,
        subprocess.CalledProcessError,
    ) as error:
        print(error, file=sys.stderr)
        return 1
    return 0
