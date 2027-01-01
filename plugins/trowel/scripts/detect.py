"""Find a project's build, lint and test commands, and the spec's
integration or end-to-end check, from files alone.

Detection reads files only; it runs nothing. Each command is
``{"cmd", "cwd", "why"}`` with ``cwd`` relative to the project root. The root
and each immediate subdirectory are checked, so a repo with ``web/`` and
``api/`` gets both. A Makefile is used only where no language marker is
found, since a Makefile target can mean anything. (Copied from joiner.)

``integration`` is trowel's: it reads the spec for a command on a line that
talks about an integration, end-to-end, acceptance or smoke check, or about
Docker, or that is a ``Verification:`` line, backticked or written bare after
"run", and skips the project's unit-test command, which such lines often name
for contrast ("unit tests run with `mage test`"). It also reads the
repository for the targets that run such checks (Makefile, magefile,
package.json scripts, justfile). It also names what the check needs before it
can start here: the programs it runs on PATH, a Docker daemon when its
definition uses one, and a dry start that compiles or lists it without running
it. The check can be any shell command (``(cd a && uv run pytest) && make e2e``):
the programs are read out of it where that can be done safely, and where it
cannot, no program is checked, so a command trowel cannot read never blocks a
build. When the
spec talks about such a check but no command can be matched, it returns
nothing and the workflow asks one cheap agent to name it.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import shutil
from pathlib import Path

from common import SKIP_DIRS  # noqa: E402


def _cmd(cmd: str, cwd: str, why: str) -> dict:
    return {"cmd": cmd, "cwd": cwd, "why": why}


def _node(d: Path, rel: str) -> dict:
    try:
        pkg = json.loads((d / "package.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    scripts = pkg.get("scripts") or {}
    pm = ("pnpm" if (d / "pnpm-lock.yaml").exists() else "yarn" if (d / "yarn.lock").exists()
          else "bun" if (d / "bun.lockb").exists() or (d / "bun.lock").exists() else "npm")
    out = {"build": [], "lint": [], "test": []}
    why = f"{rel or '.'}/package.json scripts"
    if "build" in scripts:
        out["build"].append(_cmd(f"{pm} run build", rel, why))
    for name in ("lint", "typecheck", "type-check", "check-types"):
        if name in scripts:
            out["lint"].append(_cmd(f"{pm} run {name}", rel, why))
    test = scripts.get("test", "")
    if test and "no test specified" not in test:
        out["test"].append(_cmd(f"{pm} test", rel, why))
    return out


def _python(d: Path, rel: str) -> dict:
    text = ""
    for name in ("pyproject.toml", "setup.cfg", "tox.ini"):
        if (d / name).exists():
            text += (d / name).read_text(encoding="utf-8", errors="replace")
    out = {"build": [], "lint": [], "test": []}
    if "pytest" in text or (d / "tests").is_dir() or (d / "conftest.py").exists():
        out["test"].append(_cmd("python3 -m pytest -q", rel, "pytest configured or tests/ present"))
    if "[tool.ruff" in text or (d / "ruff.toml").exists():
        out["lint"].append(_cmd("ruff check .", rel, "ruff configured"))
    if "[tool.mypy" in text or (d / "mypy.ini").exists():
        out["lint"].append(_cmd("mypy .", rel, "mypy configured"))
    return out


def _makefile(d: Path, rel: str) -> dict:
    text = (d / "Makefile").read_text(encoding="utf-8", errors="replace")
    targets = set(re.findall(r"^([A-Za-z][\w.-]*)\s*:(?!=)", text, re.MULTILINE))
    out = {"build": [], "lint": [], "test": []}
    for kind, names in (("build", ("build",)), ("lint", ("lint", "vet", "check")), ("test", ("test",))):
        for n in names:
            if n in targets:
                out[kind].append(_cmd(f"make {n}", rel, f"Makefile target {n}"))
                break
    return out


def _detect_dir(d: Path, rel: str) -> dict:
    found = []
    if (d / "go.mod").exists():
        found.append({"build": [_cmd("go build ./...", rel, "go.mod")],
                      "lint": [_cmd("go vet ./...", rel, "go.mod")],
                      "test": [_cmd("go test ./...", rel, "go.mod")]})
    if (d / "package.json").exists():
        found.append(_node(d, rel))
    if (d / "Cargo.toml").exists():
        found.append({"build": [_cmd("cargo build --all-targets", rel, "Cargo.toml")],
                      "lint": [_cmd("cargo clippy --all-targets", rel, "Cargo.toml, cargo-clippy installed")]
                      if shutil.which("cargo-clippy") else [],
                      "test": [_cmd("cargo test", rel, "Cargo.toml")]})
    if any((d / n).exists() for n in ("pyproject.toml", "setup.py", "setup.cfg")):
        found.append(_python(d, rel))
    if (d / "pom.xml").exists():
        found.append({"build": [_cmd("mvn -q -DskipTests package", rel, "pom.xml")], "lint": [],
                      "test": [_cmd("mvn -q test", rel, "pom.xml")]})
    elif (d / "build.gradle").exists() or (d / "build.gradle.kts").exists():
        gw = "./gradlew" if (d / "gradlew").exists() else "gradle"
        found.append({"build": [_cmd(f"{gw} assemble", rel, "build.gradle")], "lint": [],
                      "test": [_cmd(f"{gw} test", rel, "build.gradle")]})
    if list(d.glob("*.sln")) or list(d.glob("*.csproj")):
        found.append({"build": [_cmd("dotnet build", rel, "*.sln/*.csproj")], "lint": [],
                      "test": [_cmd("dotnet test", rel, "*.sln/*.csproj")]})
    if not found and (d / "Makefile").exists():
        found.append(_makefile(d, rel))
    merged = {"build": [], "lint": [], "test": []}
    for f in found:
        for k in merged:
            merged[k].extend(f.get(k, []))
    return merged


def detect(root: Path) -> dict:
    root = Path(root)
    out = _detect_dir(root, "")
    for d in sorted(p for p in root.iterdir() if p.is_dir()):
        if d.name in SKIP_DIRS or d.name.startswith("."):
            continue
        sub = _detect_dir(d, d.name)
        for k in out:
            out[k].extend(sub[k])
    return out


# ---------------------------------------------------------------------------
# The integration or end-to-end check
# ---------------------------------------------------------------------------
INTEG_WORDS = re.compile(r"\b(e2e|end[- ]to[- ]end|integration|acceptance|smoke)\b", re.IGNORECASE)
RUNNERS = ("make", "mage", "npm", "pnpm", "yarn", "bun", "npx", "just", "task", "go", "pytest", "python", "python3",
           "cargo", "mvn", "gradle", "./gradlew", "dotnet", "bash", "sh", "docker", "tox", "nox", "uv")
# What says a check uses containers. "kind" and "compose" count only as the tools: `kind create cluster`,
# `compose up`, compose.yaml. The bare words matched "this kind of", "compose" and "decompose" in ordinary
# files and asked a pytest suite for a Docker daemon.
NEEDS_DOCKER = re.compile(
    r"docker|testcontainers|podman"
    r"|\bkind\s+(?:create|delete|load|get|export|build)\b|\bkind\.x-k8s\.io|sigs\.k8s\.io/kind|kindest/node"
    r"|\bcompose\s+(?:up|down|run|exec|build|pull|start|stop|-f|--file)\b|\bcompose[\w.-]*\.ya?ml\b",
    re.IGNORECASE)
SPAN = re.compile(r"`([^`\n]+)`")
BARE = re.compile(r"(?:\b(?:run|runs|running)|verification:)[\s*_]+((?:make|mage|just|task)\s+[a-z][\w:.-]*)", re.IGNORECASE)
VERIFY_LINE = re.compile(r"\bverification:", re.IGNORECASE)
UNIT_NAMES = {"test", "tests", "unit", "unittest", "check"}


def _make_targets(d: Path, rel: str) -> list[dict]:
    f = d / "Makefile"
    if not f.is_file():
        return []
    lines = f.read_text(encoding="utf-8", errors="replace").splitlines()
    out = []
    for i, line in enumerate(lines):
        m = re.match(r"^([A-Za-z][\w.-]*)\s*:(?!=)", line)
        if m:
            body = [line] + [x for x in lines[i + 1:i + 40] if x.startswith("\t")]
            out.append({"cmd": f"make {m.group(1)}", "cwd": rel, "name": m.group(1), "why": f"{rel or '.'}/Makefile target {m.group(1)}",
                        "text": "\n".join(body)})
    return out


def _mage_targets(d: Path, rel: str) -> list[dict]:
    files = [d / "magefile.go"] if (d / "magefile.go").is_file() else sorted((d / "magefiles").glob("*.go"))
    out = []
    for f in files:
        text = f.read_text(encoding="utf-8", errors="replace")
        for m in re.finditer(r"^func ([A-Z]\w*)\(\)\s*(?:error\s*)?\{", text, re.MULTILINE):
            name = m.group(1)[0].lower() + m.group(1)[1:]
            body = text[m.start():text.find("\n}", m.start()) + 2]
            out.append({"cmd": f"mage {name}", "cwd": rel, "name": name, "why": f"{f.relative_to(d.parent if rel else d)} func {m.group(1)}",
                        "text": body})
    return out


def _script_targets(d: Path, rel: str) -> list[dict]:
    out = []
    try:
        pkg = json.loads((d / "package.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        pkg = {}
    pm = ("pnpm" if (d / "pnpm-lock.yaml").exists() else "yarn" if (d / "yarn.lock").exists()
          else "bun" if (d / "bun.lockb").exists() or (d / "bun.lock").exists() else "npm")
    for name, body in (pkg.get("scripts") or {}).items():
        out.append({"cmd": f"{pm} run {name}", "cwd": rel, "name": name, "why": f"{rel or '.'}/package.json script {name}", "text": str(body)})
    jf = d / "justfile"
    if jf.is_file():
        for m in re.finditer(r"^([A-Za-z][\w-]*)[^:\n]*:(?!=)", jf.read_text(encoding="utf-8", errors="replace"), re.MULTILINE):
            out.append({"cmd": f"just {m.group(1)}", "cwd": rel, "name": m.group(1), "why": f"{rel or '.'}/justfile recipe {m.group(1)}", "text": m.group(0)})
    return out


def targets(root: Path) -> list[dict]:
    """Every command a project defines as a named target, at the root and one level down."""
    root = Path(root)
    dirs = [(root, "")] + [(d, d.name) for d in sorted(p for p in root.iterdir() if p.is_dir())
                           if d.name not in SKIP_DIRS and not d.name.startswith(".")]
    out = []
    for d, rel in dirs:
        out += _make_targets(d, rel) + _mage_targets(d, rel) + _script_targets(d, rel)
    return out


def _norm_cmd(cmd: str) -> str:
    c = " ".join(cmd.split()).lower()
    return re.sub(r"^(npm|pnpm|yarn|bun) (?:run )?", r"\1 run ", c)


ENV_PREFIX = re.compile(r"^(?:[A-Za-z_][A-Za-z0-9_]*=\S*\s+)+")
CD_PREFIX = re.compile(r"^cd\s+([\w./\-]+)\s*&&\s*(.+)$")


def _spec_commands_in(spec_text: str) -> list[tuple[str, str]]:
    """(command, directory) for commands on spec lines that talk about an integration, end-to-end or Docker check, or verify one.

    A command is backticked, or written bare after "run" or "Verification:"
    when its runner is a task runner (``Run mage metrics: it boots…``).
    The directory is what the spec says to run it from, "" when it says nothing:
    ``cd platform && npm test`` runs in platform, and so does a later command
    on the same line that names no directory of its own. Leading ``VAR=value``
    words stay part of the command."""
    out: list[tuple[str, str]] = []
    for line in spec_text.splitlines():
        if not (INTEG_WORDS.search(line) or NEEDS_DOCKER.search(line) or VERIFY_LINE.search(line)):
            continue
        spans = [s.strip() for s in SPAN.findall(line)] + [m.group(1).rstrip(":.") for m in BARE.finditer(SPAN.sub("", line))]
        line_dir = ""
        for span in spans:
            where = line_dir
            m = CD_PREFIX.match(span)
            if m:
                where = line_dir = m.group(1).rstrip("/")
                span = m.group(2).strip()
            bare = ENV_PREFIX.sub("", span)
            if bare.split(" ")[0] in RUNNERS and len(bare.split()) >= 2 and span not in [c for c, _ in out]:
                out.append((span, where))
    return out


def _spec_commands(spec_text: str) -> list[str]:
    return [c for c, _ in _spec_commands_in(spec_text)]


def _bare(cmd: str) -> str:
    return ENV_PREFIX.sub("", cmd.strip())


def _target_for(cmd: str, where: str, tg: list[dict]) -> dict | None:
    """The target a spec command runs: the same command, or that command with arguments after it
    (``npm run test:ui -- landing`` runs the ``test:ui`` script).
    Several directories can define the same name; the one the spec names wins, then the root."""
    c = _norm_cmd(_bare(cmd))
    if re.match(r"^make -c ", c):
        return None  # names its own directory; the checks below handle it as before
    hits = [t for t in tg if c == _norm_cmd(t["cmd"]) or c.startswith(_norm_cmd(t["cmd"]) + " ")]
    if not hits:
        return None
    longest = max(len(_norm_cmd(t["cmd"])) for t in hits)
    hits = [t for t in hits if len(_norm_cmd(t["cmd"])) == longest]
    best = next((t for t in hits if where and t["cwd"] == where), None) or next((t for t in hits if not t["cwd"]), None) \
        or (hits[0] if len(hits) == 1 else None)
    return dict(best, cmd=cmd) if best else None


MANIFEST = {"npm": "package.json", "pnpm": "package.json", "yarn": "package.json", "bun": "package.json",
            "make": "Makefile", "just": "justfile"}


def _home_for(root: Path, cmd: str, where: str) -> str:
    """Where a command the build has still to write will run: the directory the spec names,
    else the root when the runner's file is there, else the one directory below it that has one."""
    if where and (Path(root) / where).is_dir():
        return where
    words = _bare(cmd).split()
    name = MANIFEST.get(words[0] if words else "")
    if not name or "-C" in words or (Path(root) / name).is_file():
        return ""
    below = [d.name for d in sorted(Path(root).iterdir()) if d.is_dir() and d.name not in SKIP_DIRS
             and not d.name.startswith(".") and (d / name).is_file()]
    return below[0] if len(below) == 1 else ""


def _is_unit_test(cmd: str, unit: set[str]) -> bool:
    """The project's unit-test command, or a task-runner target named like one: not an integration check."""
    words = _norm_cmd(cmd).split()
    if _norm_cmd(cmd) in unit:
        return True
    return len(words) == 2 and words[0] in ("make", "mage", "just", "task") and words[1] in UNIT_NAMES


# ---------------------------------------------------------------------------
# Reading a check's command
# ---------------------------------------------------------------------------
_OPERATORS = set("();<>|&")
# Words the shell runs itself, so there is no program to look for.
_BUILTINS = {"cd", "pushd", "popd", "export", "unset", "set", "source", ".", "echo", "printf", "test", "[", "[[", "true",
             "false", ":", "wait", "read", "trap", "umask", "ulimit", "shift", "return", "exit", "local", "declare",
             "typeset", "readonly", "alias", "unalias", "kill", "type", "hash", "let", "break", "continue", "getopts",
             "shopt", "eval", "command", "builtin", "pwd"}
# After these the next word is still a command.
_OPENERS = {"{", "!", "do", "time"}
_PREFIXES = {"exec", "nohup", "env"}
_CLOSERS = {"}", "done", "for", "select"}
# A command that asks whether something is there. What follows it up to the next `;` may be a program the
# command is written to do without (`command -v nvm && nvm use; npm test`), so it is not checked.
_GUARDS = {"test", "[", "[[", "command", "type", "hash", "which"}
# With these in it, which programs the command must have cannot be told from the text alone: a branch that
# may never run (`a || b`, if, while), a function it defines, a case pattern, a here-document's body.
# Nothing is checked then.
_UNREADABLE = {"case", "function", "if", "while", "until"}
_ASSIGN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")


def _tokens(cmd: str) -> list[str] | None:
    """The command as shell words, operators apart from the words they touch; None when it cannot be split."""
    try:
        lex = shlex.shlex(cmd, posix=True, punctuation_chars=True)
        lex.whitespace_split = True
        return list(lex)
    except ValueError:
        return None


def _is_op(tok: str) -> bool:
    return bool(tok) and set(tok) <= _OPERATORS


def _read(cmd: str, depth: int = 0) -> dict:
    """What a shell command runs, read from its text.

    ``programs``: each program it starts, in order, as ``(word, directory)``; ``directory`` is
    where the command has moved to by then with ``cd`` ("" at the start, None when it cannot be
    known). ``paths``: the arguments that look like paths, with the same directory.
    ``simple``: one program and its arguments, nothing else; ``words`` are then its words.
    ``ok``: False when the command could not be read; it then names no programs at all."""
    none = {"ok": False, "programs": [], "paths": [], "simple": False, "words": _bare(cmd).split()}
    toks = _tokens(cmd)
    if toks is None or depth > 3:
        return none
    if any(t in _UNREADABLE or (_is_op(t) and any(x in t for x in ("()", "||", "<<"))) for t in toks):
        return none
    programs: list[tuple[str, str | None]] = []
    paths: list[tuple[str, str | None]] = []
    here: str | None = ""
    saved: list[str | None] = []
    at_start, simple, guarded, i = True, True, False, 0
    while i < len(toks):
        t = toks[i]
        i += 1
        if _is_op(t):
            simple = False
            for ch in t:  # `((` and `))` come as one token
                if ch == "(":
                    saved.append(here)
                elif ch == ")" and saved:
                    here = saved.pop()
            if ";" in t or "(" in t or ")" in t:
                guarded = False
            if t.rstrip("&").endswith(("<", ">")):
                i += 1  # the word after a redirection is a file, not a command or an argument
            else:
                at_start = not t.endswith(")")  # after a closed group come operators, not a new command
            continue
        if not at_start:
            if "/" in t and not t.startswith("-"):
                paths.append((t, here))
            continue
        if _ASSIGN.match(t):
            continue
        if t in _OPENERS:
            simple = False
            continue
        if t in _PREFIXES:
            simple = False
            if i < len(toks) and toks[i].startswith("-"):
                at_start = False  # options of the prefix itself: what follows them is not known to be a program
            continue
        at_start = False
        if t in _CLOSERS:
            simple = False
            continue
        if t in ("cd", "pushd"):
            simple = False
            to = toks[i] if i < len(toks) and not _is_op(toks[i]) else ""
            plain = bool(to) and re.fullmatch(r"[\w./+\-]+", to) and not to.startswith(("/", "-"))
            here = os.path.normpath(os.path.join(here, to)) if plain and here is not None else None
            if plain:
                i += 1
            continue
        if t in ("bash", "sh", "zsh", "dash") and "-c" in toks[i:i + 3]:
            simple = False
            k = toks.index("-c", i) + 1
            inner = _read(toks[k], depth + 1) if k < len(toks) else none
            if not inner["ok"]:
                return none
            join = lambda d: d if here == "" else None if d is None or here is None else os.path.normpath(os.path.join(here, d))  # noqa: E731
            programs += [(w, join(d)) for w, d in inner["programs"]]
            paths += [(w, join(d)) for w, d in inner["paths"]]
            while i < len(toks) and not _is_op(toks[i]):
                i += 1
            continue
        if t in _GUARDS:
            guarded = True
        if guarded or t in _BUILTINS or t.startswith("-") or re.search(r"[$`*?\[\]{}~=\\\s]", t):
            simple = False
            continue
        programs.append((t, here))
    simple = simple and len(programs) == 1
    return {"ok": True, "programs": programs, "paths": paths, "simple": simple, "words": _bare(cmd).split()}


def _paths_in(cmd: str) -> list[str]:
    """The paths a command names, from the project directory it is run in (``cd a && pytest tests/x`` names ``a/tests/x``)."""
    r = _read(cmd)
    if not r["ok"]:
        return [t for t in cmd.split()[1:] if "/" in t and not t.startswith("-")]
    # A program named by path (`./scripts/e2e.sh`) is part of the check's definition. A directory the command
    # only moves into is not: `cd plugins/forge && uv run pytest` made every file of that plugin the definition.
    named = r["paths"] + [(w, d) for w, d in r["programs"] if "/" in w and not w.startswith("/")]
    return list(dict.fromkeys(os.path.join(d, w) if d else w for w, d in named if d is not None))


def _runner_needs(cmd: str) -> list[dict]:
    """What must be true of each program the command starts: on PATH, or an executable file where it is named by path."""
    needs, seen = [], set()
    for prog, where in _read(cmd)["programs"]:
        if prog in seen or prog in ("bash", "sh") or prog.startswith("/"):
            continue
        seen.add(prog)
        if "/" in prog:
            if where == "":  # after a cd, a relative path is no longer one from the check's directory
                needs.append({"what": f"{prog} exists", "command": f"test -x {shlex.quote(prog)}"})
        else:
            needs.append({"what": f"{prog} on PATH", "command": f"command -v {shlex.quote(prog)}"})
    return needs


def _files_under(d: Path, limit: int = 400) -> list[Path]:
    """Up to ``limit`` files under a directory, leaving out installed dependencies, caches and build output."""
    out: list[Path] = []
    for base, dirs, names in os.walk(d):
        dirs[:] = sorted(x for x in dirs if x not in SKIP_DIRS and not x.startswith("."))
        for n in sorted(names):
            out.append(Path(base) / n)
            if len(out) >= limit:
                return out
    return out


def describe(root: Path, cmd: str, cwd: str = "", why: str = "", text: str = "", exists: bool = True) -> dict:
    """An integration check with what it needs before it can start here.

    Only a simple command (one program and its arguments) gets a dry start: a dry start built
    from the first word of ``make a && make b`` would run the second half for real."""
    root = Path(root)
    read = _read(cmd)
    words = read["words"] if read["simple"] else []
    runner = words[0] if words else ""
    needs = _runner_needs(cmd)
    body = text
    for p in _paths_in(cmd):
        d = root / cwd / p.replace("/...", "").rstrip("/")
        for f in [d] if d.is_file() else _files_under(d) if d.is_dir() else []:
            try:
                if f.is_file() and f.stat().st_size < 500_000:
                    body += f.read_text(encoding="utf-8", errors="replace") + "\n"
            except OSError:
                continue
    if NEEDS_DOCKER.search(body) or any(p in ("docker", "docker-compose", "podman", "kind") for p, _ in read["programs"]):
        needs.append({"what": "a running Docker daemon (the check's definition uses containers)", "command": "docker info"})
    dry = "mage -l" if runner == "mage" else None
    if exists:
        if runner == "make" and len(words) > 1:
            # Keep every argument: `make -C dir target` dry-runs as `make -n -C dir target`.
            # Keeping only the second word turned it into `make -n -C`, which prints make's usage.
            dry = f"make -n {' '.join(words[1:])}"
        elif runner == "go" and len(words) > 1 and words[1] == "test":
            tags = next((w for w in words if w.startswith("-tags")), "")
            tagval = words[words.index(tags) + 1] if tags == "-tags" and words.index(tags) + 1 < len(words) else ""
            pkgs = [w for w in words[2:] if w.startswith(("./", "."))] or ["./..."]
            dry = f"go vet {('-tags ' + tagval + ' ') if tagval else (tags + ' ' if tags else '')}{' '.join(pkgs)}"
        elif runner in ("pytest",) or (runner in ("python", "python3") and "pytest" in words):
            dry = f"{cmd} --collect-only -q"
    return {"command": cmd, "cwd": cwd, "source": why, "exists": exists, "needs": needs, "dry_run": dry}


def integration(root: Path, spec_text: str) -> dict:
    """{"found": dict|None, "asked": bool}: the check the spec asks for, if code can name it.

    asked is False when the spec never mentions an integration, end-to-end,
    acceptance or smoke check; then there is nothing to find."""
    asked = bool(INTEG_WORDS.search(spec_text))
    if not asked:
        return {"found": None, "asked": False}
    tg = targets(root)
    by_cmd = {_norm_cmd(t["cmd"]): t for t in tg}
    unit = {_norm_cmd(c["cmd"]) for c in detect(root)["test"]}
    dirs = dict(_spec_commands_in(spec_text))
    named = [c for c in dirs if not _is_unit_test(_bare(c), unit)]
    for c in named:
        t = _target_for(c, dirs[c], tg)
        if t:
            return {"found": describe(root, t["cmd"], t["cwd"], f"the spec names `{c}`; {t['why']}", t["text"]), "asked": True}
    # A task-runner command whose target the repo does not define yet: the name alone
    # (`make test-integration`) does not prove the check exists, so it falls through
    # to the "build writes it" case rather than being dry-started against a missing target.
    runners = ("make", "mage", "just", "npm", "pnpm", "yarn", "bun")
    for c in named:
        b = _bare(c)
        if any((Path(root) / dirs[c] / p.replace("/...", "").rstrip("/")).exists() for p in _paths_in(b)) or (
                INTEG_WORDS.search(b) and b.split()[0] not in runners):
            return {"found": describe(root, c, dirs[c] if (Path(root) / dirs[c]).is_dir() else "", f"the spec names `{c}`"), "asked": True}
    # Prefer a target whose name says what it checks over a dev loop or composite gate
    # named earlier on the same lines (`make dev-up` before `make test-integration`).
    for c in sorted(named, key=lambda c: not INTEG_WORDS.search(c)):
        if _bare(c).split()[0] in runners:
            # A suite the build will write: it will run like the project's other such suites.
            kin = "\n".join(t["text"] for t in tg if INTEG_WORDS.search(t["name"]) and t["cmd"].split()[0] == _bare(c).split()[0])
            home = _home_for(root, c, dirs[c])
            return {"found": describe(root, c, home, f"the spec names `{c}`; no such target exists yet, so the build writes it"
                                      + (f" (run from {home}/)" if home else ""), kin, exists=False), "asked": True}
    hits = [t for t in tg if INTEG_WORDS.search(t["name"])]
    if len(hits) == 1:
        t = hits[0]
        return {"found": describe(root, t["cmd"], t["cwd"], f"{t['why']} (the spec asks for such a check and names no command)",
                                  t["text"]), "asked": True}
    return {"found": None, "asked": True}
