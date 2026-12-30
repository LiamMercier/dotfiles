# dotfiles
backup repository for my dotfiles

## install

Run from the repository root as your regular user:

```
python3 install.py --dry-run        # Preview what files and packages would be changed
python3 install.py                  # Install dotfiles and packages
python3 install.py --y              # Install and pass -y to apt-get install
python3 install.py --skip-packages  # Install dotfiles without changing packages
```

## Notes

- If `sudo` is unavailable, only the package dry run will work
- If `apt-get` is unavailable, package installation will be skipped entirely
