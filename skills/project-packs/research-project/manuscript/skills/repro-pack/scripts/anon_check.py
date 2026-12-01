#!/usr/bin/env python3
"""Anonymisation pass for a double-blind code or artifact release.

Scans a directory, normally the package assemble.py wrote, for what identifies
the authors: identity terms you pass (names, user names, lab, institution, the
accounts you use on GitHub, Hugging Face or W&B), home-directory paths, e-mail
addresses, git metadata, notebook outputs, PDF author fields and compiled Python
files (they embed the build machine's paths). Stdlib only; it reads files and
never touches the network. It is not a secret scanner.

Findings that leak fail the pass (exit 1). Three kinds are listed for review
without failing, because only you know whether they are yours: accounts named
in URLs, full commit hashes (a public repository can be found from one) and
copyright lines (a vendored dependency keeps its own).

Usage:
    python anon_check.py <dir> [--identity TEXT ...] [--no-defaults]

By default the current OS user name, the home directory and git's user.name and
user.email are added to the identity terms; --no-defaults leaves them out.
Exit codes: 0 nothing leaks (reviews may remain), 1 something leaks, 2 usage error.
"""
import argparse
import getpass
import json
import os
import re
import subprocess
import sys
from collections import Counter, namedtuple

REVIEW_KINDS = {"account", "commit", "copyright", "unscanned"}
MAX_BYTES = 5_000_000
GENERIC_USERS = {"user", "username", "ubuntu", "runner", "root", "jovyan", "you", "me",
                 "name", "public", "shared", "default", "admin", "runneradmin"}
METADATA_DIRS = {"__pycache__": "compiled Python files embed the build machine's paths",
                 ".ipynb_checkpoints": "notebook checkpoints keep old outputs",
                 "wandb": "W&B run directories record user, host and paths"}

HOME_RE = re.compile(r"(?<![\w.\-/\\])(?:/home/|/Users/|[A-Za-z]:[\\/]{1,2}Users[\\/]{1,2})"
                     r"([A-Za-z0-9._\-]+)")
EMAIL_RE = re.compile(r"\b([A-Za-z0-9._%+\-]+)@([A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)*\.[A-Za-z]{2,})\b")
ACCOUNT_RE = re.compile(r"(?:github\.com|gitlab\.com|bitbucket\.org|huggingface\.co|hf\.co|"
                        r"wandb\.ai|ghcr\.io)[/:]+(?:datasets/|spaces/)?([A-Za-z0-9][A-Za-z0-9._\-]*)",
                        re.I)
COMMIT_RE = re.compile(r"(?<![0-9a-fA-F])[0-9a-f]{40}(?![0-9a-fA-F])")
COPYRIGHT_RE = re.compile(r"\bcopyright\b\s*(?:\(c\)|©)?\s*\d{4}", re.I)
PDF_AUTHOR_RE = re.compile(rb"/Author\s*\(([^)]+)\)")
PLACEHOLDER_DOMAINS = ("example.com", "example.org", "example.net")


class Finding(namedtuple("Finding", "path line kind detail")):
    @property
    def fails(self):
        return self.kind not in REVIEW_KINDS


def default_identities():
    """The OS user, the home directory and git's configured identity, when known."""
    terms = []
    try:
        user = getpass.getuser()
        if len(user) >= 3 and user.lower() not in GENERIC_USERS:
            terms.append(user)
    except Exception:
        pass
    terms.append(os.path.expanduser("~"))
    for key in ("user.name", "user.email"):
        try:
            out = subprocess.run(["git", "config", "--get", key], capture_output=True,
                                 text=True, timeout=10)
            if out.returncode == 0 and out.stdout.strip():
                terms.append(out.stdout.strip())
        except (OSError, subprocess.SubprocessError):
            pass
    return terms


def _term_re(term):
    body = r"\s+".join(re.escape(part) for part in term.split())
    return re.compile(r"(?<![A-Za-z0-9])" + body + r"(?![A-Za-z0-9])", re.I)


def _scan_text(rel, text, term_res, out):
    for n, line in enumerate(text.splitlines(), 1):
        for term, rx in term_res:
            if rx.search(line):
                out.append(Finding(rel, n, "identity", term))
        for m in HOME_RE.finditer(line):
            if m.group(1).lower() not in GENERIC_USERS:
                out.append(Finding(rel, n, "path", m.group(0)))
        for m in EMAIL_RE.finditer(line):
            local, domain = m.group(1).lower(), m.group(2).lower()
            if domain in PLACEHOLDER_DOMAINS or domain.endswith(".example") or local in {"git", "anonymous", "anon"}:
                continue
            out.append(Finding(rel, n, "email", m.group(0)))
        for m in ACCOUNT_RE.finditer(line):
            out.append(Finding(rel, n, "account", m.group(1)))
        for m in COMMIT_RE.finditer(line):
            out.append(Finding(rel, n, "commit", m.group(0)))
        if COPYRIGHT_RE.search(line):
            out.append(Finding(rel, n, "copyright", line.strip()[:120]))


def _scan_file(path, rel, term_res, out):
    name = os.path.basename(path)
    if name in (".git", ".gitmodules"):
        out.append(Finding(rel, 0, "git", "git metadata"))
        return
    if name == ".DS_Store":
        out.append(Finding(rel, 0, "metadata", "Finder metadata lists folder names"))
        return
    if name.endswith((".pyc", ".pyo")):
        out.append(Finding(rel, 0, "metadata", "compiled Python file embeds the build machine's paths"))
        return
    try:
        size = os.path.getsize(path)
        if size > MAX_BYTES:
            out.append(Finding(rel, 0, "unscanned", f"{size} bytes; larger than the scan limit"))
            return
        with open(path, "rb") as fh:
            data = fh.read()
    except OSError as e:
        out.append(Finding(rel, 0, "unscanned", str(e)))
        return
    if data.startswith(b"%PDF"):
        for m in PDF_AUTHOR_RE.finditer(data):
            if m.group(1).strip():
                out.append(Finding(rel, 0, "metadata", "PDF author field: " +
                                   m.group(1).decode("latin-1")[:80]))
        return
    if b"\x00" in data[:8192]:
        return  # binary: weights, archives, images
    text = data.decode("utf-8", errors="replace")
    if name.endswith(".ipynb"):
        try:
            nb = json.loads(text)
            cells = [c for c in nb.get("cells", []) if c.get("outputs")]
            if cells:
                out.append(Finding(rel, 0, "notebook", f"{len(cells)} cells keep outputs; clear them"))
        except (ValueError, AttributeError):
            pass
    _scan_text(rel, text, term_res, out)


def scan(root, identities=(), defaults=True):
    """Every finding under root, sorted by path, line and kind."""
    terms = [t for t in list(identities) + (default_identities() if defaults else []) if t.strip()]
    term_res = [(t, _term_re(t)) for t in dict.fromkeys(terms)]
    out = []
    for dirpath, dirnames, filenames in os.walk(root):
        for d in list(dirnames):
            rel = os.path.relpath(os.path.join(dirpath, d), root).replace(os.sep, "/")
            if d == ".git":
                out.append(Finding(rel, 0, "git", "git metadata directory"))
                dirnames.remove(d)
            elif d in METADATA_DIRS:
                out.append(Finding(rel, 0, "metadata", METADATA_DIRS[d]))
                dirnames.remove(d)
        for f in filenames:
            path = os.path.join(dirpath, f)
            rel = os.path.relpath(path, root).replace(os.sep, "/")
            for term, rx in term_res:
                if rx.search(rel):
                    out.append(Finding(rel, 0, "identity", term + " (in the file path)"))
            _scan_file(path, rel, term_res, out)
    return sorted(out, key=lambda f: (f.path, f.line, f.kind, f.detail))


def accounts(findings):
    """How often each account is named in a URL."""
    return dict(Counter(f.detail for f in findings if f.kind == "account"))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Find what identifies the authors before a double-blind release.")
    ap.add_argument("dir")
    ap.add_argument("--identity", action="append", default=[],
                    help="a name, user name, lab, institution or account to look for (repeatable)")
    ap.add_argument("--no-defaults", action="store_true",
                    help="do not add the OS user, home directory and git identity")
    args = ap.parse_args(argv)
    if not os.path.isdir(args.dir):
        sys.stderr.write(f"not a directory: {args.dir}\n")
        return 2
    found = scan(args.dir, args.identity, defaults=not args.no_defaults)
    leaks = [f for f in found if f.fails]
    reviews = [f for f in found if not f.fails]
    for f in leaks:
        print(f"{f.path}:{f.line}: {f.kind}: {f.detail}")
    if reviews:
        print("\nReview (does not fail the pass):")
        acc = accounts(found)
        if acc:
            print("  accounts named in URLs: " + ", ".join(f"{a} ({n})" for a, n in sorted(acc.items())))
        for f in reviews:
            if f.kind != "account":
                print(f"  {f.path}:{f.line}: {f.kind}: {f.detail}")
    print(f"\n{len(leaks)} leaking finding(s); {len(reviews)} to review.")
    return 1 if leaks else 0


if __name__ == "__main__":
    sys.exit(main())
