import argparse
import filecmp
import os
import shutil
import subprocess
from pathlib import Path

SOURCE_DIR = Path.cwd()
HOME_DIR = Path.home()

EXCLUDED = {".git", "install.py", "README.md"}
PACKAGES = [
    "git"
]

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

def install_packages(dry_run: bool, assume_yes: bool) -> None:
    if not PACKAGES:
        return

    # TODO: support other package managers later if we end up needing to.
    if shutil.which("apt-get") is None:
        print("apt-get not found. Skipping package installation.")
        return

    install_args = ["install", "--no-upgrade", "--no-remove"]

    if dry_run:
        print("Would run: sudo apt-get update")
        print("Simulating installation using existing package indexes.", flush=True)
        print(f"apt-get --simulate {' '.join(install_args)} {' '.join(PACKAGES)}\n")
        subprocess.run(
            ["apt-get", "--simulate", *install_args, *PACKAGES],
            check=True,
        )
        return

    if shutil.which("sudo") is None:
        raise RuntimeError(
            "Package installation requires sudo. Use --skip-packages for dotfiles only."
        )

    if assume_yes:
        install_args.append("-y")

    subprocess.run(["sudo", "apt-get", "update"], check=True)
    subprocess.run(["sudo", "apt-get", *install_args, *PACKAGES], check=True)

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run",
                        action="store_true",
                        help="Simulate package installation and preview file changes")
    parser.add_argument("--skip-packages",
                        action="store_true",
                        help="Skip the APT update and package installation")
    parser.add_argument("--y",
                        action="store_true",
                        dest="assume_yes",
                        help="Pass -y to apt-get install to accept its prompts")

    args = parser.parse_args()

    # Prevent running this script with sudo, so we can ensure the HOME_DIR
    # that we pass is actually the one we want to install into.
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        parser.exit(1, "Error: Run install.py as your regular user without sudo.\n")

    try:
        if not args.skip_packages:
            print("Attempting to install packages.\n")
            install_packages(dry_run=args.dry_run, assume_yes=args.assume_yes)
        print("\nAttempting to add dotfiles.\n")
        install_dotfiles(dry_run=args.dry_run)
    except Exception as error:
        parser.exit(1, f"Error: {error}\n")

    return 0

if __name__ == "__main__":
    raise SystemExit(main())
