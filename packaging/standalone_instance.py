"""Hold a per-user GUI lock through exec without passing it to child processes."""

import errno
import fcntl
import os
from pathlib import Path
import sys

NON_GUI_OPTIONS = {
    "netmon-linux-reader-standalone": {"-h", "--help", "--version"},
    "netmon-secure-browser-standalone": {"--check-runtime"},
}


def main():
    command = sys.argv[1:]
    package = Path(__file__).resolve().parent.name
    if len(command) == 2 and command[1] in NON_GUI_OPTIONS[package]:
        os.execv(command[0], command)

    state = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local/state")
    locks = state / "netmonroots"
    try:
        locks.mkdir(parents=True, mode=0o700, exist_ok=True)
        flags = os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW
        fd = os.open(locks / f"{package}.lock", flags, 0o600)
        try:
            fcntl.lockf(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            if exc.errno not in (errno.EACCES, errno.EAGAIN):
                raise
            print(f"{package}: Die Anwendung läuft bereits.", file=sys.stderr)
            return 1
        os.set_inheritable(fd, True)
        os.execv(command[0], command)
    except OSError as exc:
        print(f"{package}: Start fehlgeschlagen: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
