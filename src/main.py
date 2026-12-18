"""xiviq: url to path.

Converts URLs (file:// and http(s)://) and plain paths into file system
paths and flags the traps: reserved Windows names, traversal, encoded
separators, Unicode form, long paths and names that collide.

>>> to_path("file:///home/a%20b/x.txt")
('/home/a b/x.txt', [])
>>> to_path("file:///C:/Users/ann/x.txt")[0]
'C:/Users/ann/x.txt'
>>> to_path("https://example.com/docs/a.html?x=1#top")[0]
'example.com/docs/a.html'
>>> to_path("file:///tmp/%2E%2E/etc")[1]
['..']
>>> to_path("C:\\\\data\\\\NUL.txt")[0]
'C:/data/NUL.txt'
>>> [f[0] for f in judge(["a/Readme.md", "a/README.md"])]
['OK', 'WARN']
>>> judge(["x/CON.txt"])[0][0]
'WARN'
>>> run([])
2
"""
import json
import re
import sys
import unicodedata
from urllib.parse import unquote_to_bytes, urlsplit

VERSION = "0.3.6"

RESERVED = {"CON", "PRN", "AUX", "NUL"} | {"COM%d" % i for i in range(1, 10)} | {"LPT%d" % i for i in range(1, 10)}


def to_path(src):
    """Return (path, flags) where flags lists structural problems seen while decoding."""
    s = src.strip()
    flags = []
    m = re.match(r"([a-zA-Z][a-zA-Z0-9+.-]*)://", s)
    if m and m.group(1).lower() in ("file", "http", "https"):
        u = urlsplit(s)
        raw = u.path
        if "%2f" in raw.lower() or "%5c" in raw.lower():
            flags.append("%2F")
        try:
            path = unquote_to_bytes(raw).decode("utf-8")
        except UnicodeDecodeError:
            return raw, ["utf8"]
        if u.scheme == "file":
            if re.match(r"/[A-Za-z]:", path):
                path = path[1:]
            elif u.netloc and u.netloc != "localhost":
                path = "//" + u.netloc + path
        else:
            path = u.netloc + path
            if u.query:
                flags.append("query")
    else:
        path = s
    path = path.replace("\\", "/")
    if any(seg == ".." for seg in path.split("/")):
        flags.append("..")
    return path, flags


def judge(paths):
    """Return [(level, message, fixed_path)] for converted paths (list of strings or (path, flags))."""
    out, seen = [], {}
    for n, item in enumerate(paths, 1):
        path, flags = (item, []) if isinstance(item, str) else item
        segs = [x for x in path.split("/") if x]
        msg = None
        level = "WARN"
        fixed = path
        if "utf8" in flags:
            msg = "percent-escapes do not decode to valid UTF-8"
        elif ".." in flags:
            msg = "the path contains .. segments and can leave the target directory"
        elif "%2F" in flags:
            msg = "an encoded slash (%2F or %5C) is part of a segment; decoding it adds a path separator"
        elif any(s.split(".")[0].upper() in RESERVED for s in segs):
            bad = next(s for s in segs if s.split(".")[0].upper() in RESERVED)
            msg = "reserved names like CON and NUL cannot be files on Windows: %s" % bad
        elif any(s[-1] in ". " for s in segs if s not in (".", "..")):
            msg = "Windows silently strips trailing dots and spaces from names"
        elif len(path) > 260:
            msg = "path length limits differ between systems and APIs: %d characters, Windows MAX_PATH is 260" % len(path)
        else:
            nfc = unicodedata.normalize("NFC", path)
            key = nfc.lower()
            if nfc != path:
                level, msg, fixed = "FIXABLE", "Unicode file names may be stored in NFC or NFD depending on the OS; use NFC", nfc
            elif key in seen:
                msg = ("case-insensitive file systems make %s and %s collide" % (paths_text(paths[seen[key] - 1]), path)
                       if paths_text(paths[seen[key] - 1]) != path else "%s repeats path %d" % (path, seen[key]))
            else:
                seen[key] = n
                level, msg = "OK", "%s%s" % (path, " (query string dropped)" if "query" in flags else "")
        out.append((level, msg, fixed))
    return out


def paths_text(item):
    return item if isinstance(item, str) else item[0]


def run(argv):
    """Check the inputs named in argv and return an exit code."""
    stop, quiet, as_json, stdin, apply = False, False, False, False, False
    files = []
    for a in argv:
        if a == "--stop":
            stop = True
        elif a == "--no-output":
            quiet = True
        elif a == "--json":
            as_json = True
        elif a == "--apply":
            apply = True
        elif a in ("--from-stdin", "-"):
            stdin = True
        elif a.startswith("--"):
            print("xiviq: unknown option " + a, file=sys.stderr)
            return 2
        else:
            files.append(a)
    if not files and not stdin:
        print("usage: xiviq FILE", file=sys.stderr)
        return 2
    try:
        text = sys.stdin.read() if stdin else open(files[0], encoding="utf-8").read()
    except (OSError, UnicodeDecodeError):
        print("xiviq: cannot read " + ("stdin" if stdin else files[0]), file=sys.stderr)
        return 2
    lines = [l for l in text.splitlines() if l.strip() and not l.startswith("#")]
    res = judge([to_path(l) for l in lines])
    if stop:
        k = next((j for j, r in enumerate(res) if r[0] != "OK"), None)
        res = res[:k + 1] if k is not None else res
    if not quiet:
        if as_json:
            print(json.dumps([{"path": n, "level": r[0], "message": r[1]} for n, r in enumerate(res, 1)], indent=2))
        else:
            for n, (lv, msg, _) in enumerate(res, 1):
                print("[%s] xiviq path=%d %s" % (lv, n, msg))
    if apply:
        data = "".join(r[2] + "\n" for r in res)
        if stdin:
            sys.stdout.write(data)
        else:
            with open(files[0] + ".fixed", "w", encoding="utf-8") as f:
                f.write(data)
    return 1 if any(r[0] != "OK" for r in res) else 0


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
