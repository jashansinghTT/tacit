"""D48: no host name or address of this box in evidence. Reads stdin (or rewrites the files named), writing <box> for
the box's host name (long and short), every address `hostname -I` lists, and both ends of SSH_CONNECTION. The values
are read at run time, so this file carries none of them."""
import os
import re
import socket
import subprocess
import sys


def values() -> list[str]:
    name = socket.gethostname()
    vals = {name, name.split(".")[0]}
    vals |= set(subprocess.run(["hostname", "-I"], capture_output=True, text=True).stdout.split())
    conn = os.environ.get("SSH_CONNECTION", "").split()
    if len(conn) == 4:
        vals |= {conn[0], conn[2]}
    return sorted((v for v in vals if v), key=len, reverse=True)


def _one(v: str) -> str:
    """v alone: not inside a longer name or address; an IPv4 address or a name may be followed by :port."""
    tail = r"(?![\w:-]|\.\d)" if ":" in v else r"(?![\w-]|\.\d)"
    return rf"(?<![\w.:-]){re.escape(v)}{tail}"


PAT = re.compile("|".join(_one(v) for v in values()))


def scrub(text: str) -> str:
    return PAT.sub("<box>", text)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        for path in sys.argv[1:]:
            with open(path, encoding="utf-8", errors="surrogateescape") as f:
                old = f.read()
            new = scrub(old)
            if new != old:
                with open(path, "w", encoding="utf-8", errors="surrogateescape") as f:
                    f.write(new)
                print(f"scrubbed {path}")
    else:
        for line in sys.stdin:
            sys.stdout.write(scrub(line))
            sys.stdout.flush()
