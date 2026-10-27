import filecmp
import shutil
import argparse
from pathlib import Path

SOURCE_DIR = Path.cwd()
HOME_DIR = Path.home()

EXCLUDED = {".git", "install.py", "README.md"}

# Update existing dotfiles, add new dotfiles, and leave
# non-managed dotfiles as is.
def overlay_file(source: Path,
                 destination: Path,
                 dry_run: bool) -> None:

    if destination.is_symlink():
        raise RuntimeError(f"Error: tried to write symlink {destination}")

    if destination.exists() and not destination.is_file():
        raise RuntimeError(f"Error: {destination} is not a file")

    # Leave identical copies alone.
    if destination.is_file() and filecmp.cmp(source, destination, shallow=False):
        print(f"Unchanged: {destination}")
        return

    # For information purposes
    replacing = destination.exists()

    # Print what we would change
    if dry_run:
        action = "Update" if replacing else "Install"
        print(f"Would {action}: {destination}")
        return

    # Update or install the relevant file
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)

    action = "Updated" if replacing else "Installed"
    print(f"{action}: {destination}")

    return

# Go through each file in the source directory and try to install.
def install_dotfiles(dry_run: bool) -> None:
    # If the source directory isn't a directory, stop immediately.
    if not SOURCE_DIR.is_dir():
        raise RuntimeError(f"Missing directory: {SOURCE_DIR}")

    for source in sorted(SOURCE_DIR.rglob("*")):
        if source.is_symlink():
            raise RuntimeError(f"Error: Tried to install symlink {source}")

        # Ignore directories in the repository.
        if not source.is_file():
            continue

        rel_path = source.relative_to(SOURCE_DIR)
        destination = HOME_DIR / rel_path

        # Prevent installing .git and other irrelevant files.
        if any(
            rel_path == Path(excluded)
            or Path(excluded) in rel_path.parents
            for excluded in EXCLUDED
        ):
            continue

        overlay_file(source, destination, dry_run)

def main() -> int:
    print("Attempting to add dotfiles.")

    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run",
                        action="store_true",
                        help="Show changes without modifications")

    args = parser.parse_args()

    try:
        install_dotfiles(dry_run=args.dry_run)
    except Exception as error:
        parser.exit(1, f"Error: {error}\n")

    return 0

if __name__ == "__main__":
    raise SystemExit(main())
