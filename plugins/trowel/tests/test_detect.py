import json
import re

import detect


def test_go_module(tmp_path):
    (tmp_path / "go.mod").write_text("module x\n")
    d = detect.detect(tmp_path)
    assert [c["cmd"] for c in d["build"]] == ["go build ./..."]
    assert [c["cmd"] for c in d["lint"]] == ["go vet ./..."]
    assert [c["cmd"] for c in d["test"]] == ["go test ./..."]


def test_node_scripts_and_package_manager(tmp_path):
    (tmp_path / "package.json").write_text(json.dumps({"scripts": {"build": "tsc", "lint": "eslint .", "test": "vitest run"}}))
    (tmp_path / "pnpm-lock.yaml").write_text("")
    d = detect.detect(tmp_path)
    assert [c["cmd"] for c in d["build"]] == ["pnpm run build"]
    assert [c["cmd"] for c in d["lint"]] == ["pnpm run lint"]
    assert [c["cmd"] for c in d["test"]] == ["pnpm test"]


def test_npm_default_test_script_is_not_a_test(tmp_path):
    (tmp_path / "package.json").write_text(json.dumps({"scripts": {"test": "echo \"Error: no test specified\" && exit 1"}}))
    assert detect.detect(tmp_path)["test"] == []


def test_python_pytest_and_ruff(tmp_path):
    (tmp_path / "pyproject.toml").write_text("[tool.pytest.ini_options]\n[tool.ruff]\n")
    d = detect.detect(tmp_path)
    assert [c["cmd"] for c in d["test"]] == ["python3 -m pytest -q"]
    assert [c["cmd"] for c in d["lint"]] == ["ruff check ."]


def test_makefile_only_without_language_markers(tmp_path):
    (tmp_path / "Makefile").write_text("build:\n\techo\ntest: build\n\techo\nvet:\n\techo\n")
    d = detect.detect(tmp_path)
    assert [c["cmd"] for c in d["build"]] == ["make build"]
    assert [c["cmd"] for c in d["lint"]] == ["make vet"]
    (tmp_path / "go.mod").write_text("module x\n")
    assert [c["cmd"] for c in detect.detect(tmp_path)["build"]] == ["go build ./..."]


def test_subdirectory_projects_carry_their_cwd(tmp_path):
    (tmp_path / "web").mkdir()
    (tmp_path / "web" / "package.json").write_text(json.dumps({"scripts": {"build": "vite build"}}))
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "node_modules" / "package.json").write_text("{}")
    d = detect.detect(tmp_path)
    assert d["build"] == [{"cmd": "npm run build", "cwd": "web", "why": "web/package.json scripts"}]


# --- the integration check ---------------------------------------------------
def test_spec_without_an_integration_check_asks_for_none(tmp_path):
    assert detect.integration(tmp_path, "- FR-1: add returns the sum\n") == {"found": None, "asked": False}


def test_spec_command_that_matches_a_makefile_target(tmp_path):
    (tmp_path / "Makefile").write_text("e2e:\n\tdocker compose up --abort-on-container-exit\nbuild:\n\techo\n")
    r = detect.integration(tmp_path, "- AC-1: the end-to-end suite passes: run `make e2e`.\n")["found"]
    assert r["command"] == "make e2e" and "the spec names `make e2e`" in r["source"]
    assert {"what": "make on PATH", "command": "command -v make"} in r["needs"]
    assert any(n["command"] == "docker info" for n in r["needs"])
    assert r["dry_run"] == "make -n e2e" and r["exists"]


def test_make_with_a_directory_keeps_its_arguments_in_the_dry_run(tmp_path):
    # A monorepo gate named as `make -C <dir> <target>`: the dry run must carry the
    # directory and the target, not stop at `-C`, which only prints make's usage.
    (tmp_path / "iac" / "platform").mkdir(parents=True)
    (tmp_path / "iac" / "platform" / "Makefile").write_text("validate:\n\ttofu validate\n")
    r = detect.integration(tmp_path, "- **Verification:** `make -C iac/platform validate`; the end-to-end gate.\n")["found"]
    assert r["command"] == "make -C iac/platform validate" and r["exists"]
    assert r["dry_run"] == "make -n -C iac/platform validate"
    assert detect.describe(tmp_path, "make -C iac/platform validate")["dry_run"] == "make -n -C iac/platform validate"


def test_mage_target_the_build_will_write_inherits_docker_from_its_siblings(tmp_path):
    (tmp_path / "magefile.go").write_text("//go:build mage\npackage main\n\nfunc Smoke() error {\n\treturn sh.Run(\"docker\", \"run\")\n}\n")
    r = detect.integration(tmp_path, "- AC-7: an integration suite, run with `mage metrics`, boots a cluster.\n")["found"]
    assert r["command"] == "mage metrics" and not r["exists"] and "the build writes it" in r["source"]
    assert r["dry_run"] == "mage -l" and any(n["command"] == "docker info" for n in r["needs"])


def test_go_test_command_on_an_integration_path(tmp_path):
    (tmp_path / "tests" / "e2e").mkdir(parents=True)
    (tmp_path / "tests" / "e2e" / "x_test.go").write_text("package e2e\n")
    r = detect.integration(tmp_path, "Integration: `go test -tags e2e ./tests/e2e/...` must pass.\n")["found"]
    assert r["command"] == "go test -tags e2e ./tests/e2e/..." and r["dry_run"] == "go vet -tags e2e ./tests/e2e/..."
    assert not any(n["command"] == "docker info" for n in r["needs"])


def test_one_integration_target_and_no_command_in_the_spec(tmp_path):
    (tmp_path / "package.json").write_text(json.dumps({"scripts": {"test:e2e": "playwright test", "build": "vite build"}}))
    r = detect.integration(tmp_path, "The acceptance tests must cover login.\n")["found"]
    assert r["command"] == "npm run test:e2e" and "names no command" in r["source"]


def test_asked_but_nothing_to_match_needs_the_finder(tmp_path):
    (tmp_path / "Makefile").write_text("e2e:\n\techo\nintegration:\n\techo\n")
    assert detect.integration(tmp_path, "An integration test proves it.\n") == {"found": None, "asked": True}


def test_unit_test_command_named_for_contrast_is_not_the_integration_check(tmp_path):
    (tmp_path / "go.mod").write_text("module x\n")
    (tmp_path / "magefile.go").write_text("//go:build mage\npackage main\n\nfunc Test() error {\n\treturn sh.RunV(\"go\", \"test\", \"./...\")\n}\n")
    spec = ("- **Verification:** mage metrics (needs Docker)\n"
            "Integration suites live in `tests/<tag>/`. Unit tests run with `mage test` (`go test ./...`).\n")
    r = detect.integration(tmp_path, spec)["found"]
    assert r["command"] == "mage metrics" and not r["exists"]


def test_make_target_named_integration_with_no_makefile_is_one_the_build_writes(tmp_path):
    r = detect.integration(tmp_path, "- **Verification:** `make test-integration` and `make e2e`\n")["found"]
    assert r["command"] == "make test-integration" and not r["exists"]
    assert r["dry_run"] is None and "the build writes it" in r["source"]


def test_a_target_named_for_integration_beats_a_dev_loop_named_first(tmp_path):
    spec = ("- **Verification:** `make check` and `make dev-up` then curl\n"
            "- **Verification:** `make test-integration` and `make e2e`\n")
    r = detect.integration(tmp_path, spec)["found"]
    assert r["command"] == "make test-integration" and not r["exists"]


def test_bare_run_command_on_a_docker_line(tmp_path):
    (tmp_path / "Makefile").write_text("e2e:\n\tdocker compose up\n")
    r = detect.integration(tmp_path, "- Run make e2e: it boots the stack in Docker and must pass.\n")["found"]
    assert r["command"] == "make e2e" and r["exists"]


def test_only_the_unit_test_named_falls_through_to_nothing(tmp_path):
    (tmp_path / "go.mod").write_text("module x\n")
    assert detect.integration(tmp_path, "Integration is out of scope; run `go test ./...`.\n") == {"found": None, "asked": True}


def test_script_named_with_arguments_runs_where_the_script_is_defined(tmp_path):
    # `npm run test:ui -- landing` runs the test:ui script, which lives one level down.
    # Naming the command without its directory made the check run at a root with no package.json.
    (tmp_path / "platform").mkdir()
    (tmp_path / "platform" / "package.json").write_text('{"scripts": {"test:ui": "playwright test", "test": "vitest"}}')
    spec = "- **Verification:** `cd platform && npm test` and `GHOST=1 npm run test:ui -- landing`; the end-to-end gate.\n"
    r = detect.integration(tmp_path, spec)["found"]
    assert r["command"] == "GHOST=1 npm run test:ui -- landing" and r["cwd"] == "platform" and r["exists"]
    assert {"what": "npm on PATH", "command": "command -v npm"} in r["needs"]


def test_script_the_build_writes_runs_in_the_directory_the_spec_names(tmp_path):
    (tmp_path / "platform").mkdir()
    (tmp_path / "platform" / "package.json").write_text('{"scripts": {"test": "vitest"}}')
    r = detect.integration(tmp_path, "- **Verification:** `cd platform && npm run test:e2e`; the end-to-end gate.\n")["found"]
    assert r["command"] == "npm run test:e2e" and r["cwd"] == "platform" and not r["exists"]
    # No directory named: the one directory that has a package.json, since the root has none.
    r = detect.integration(tmp_path, "- AC-2: the end-to-end suite passes: `npm run test:e2e`.\n")["found"]
    assert r["cwd"] == "platform" and not r["exists"]


# --- a check written as a compound shell command -------------------------------
FINDER_CMD = ("(cd plugins/forge && uv run --with pytest pytest -q) && (cd plugins/foundry/mcp-server && "
              "uv run --with pytest pytest -q tests/test_measure_run.py tests/test_agent_frontmatter_parse.py)")


def _needs(root, cmd):
    return [n["command"] for n in detect.describe(root, cmd)["needs"]]


def test_compound_command_checks_the_programs_it_runs_not_its_first_word(tmp_path):
    # `command -v (cd` is a shell syntax error, which blocked a build whose check was valid.
    assert _needs(tmp_path, FINDER_CMD) == ["command -v uv"]
    assert _needs(tmp_path, "{ make e2e; }") == ["command -v make"]
    assert _needs(tmp_path, "! make e2e") == ["command -v make"]
    assert _needs(tmp_path, "cd plugins/forge && uv run --with pytest pytest -q") == ["command -v uv"]
    assert _needs(tmp_path, "bash -c 'cd plugins/forge && uv run pytest'") == ["command -v uv"]
    assert _needs(tmp_path, "FOO=1 (cd x && make e2e)") == ["command -v make"]  # not valid shell; still no `command -v (cd`
    assert _needs(tmp_path, "(cd a&&make x)&&(cd b&&npm test)") == ["command -v make", "command -v npm"]
    for cmd in (FINDER_CMD, "{ make e2e; }", "! make e2e", "make a && make b"):
        assert detect.describe(tmp_path, cmd)["dry_run"] is None  # a dry start of the first word would run the rest for real


def test_simple_commands_keep_their_runner_check_and_dry_start(tmp_path):
    assert _needs(tmp_path, "make e2e") == ["command -v make"]
    assert _needs(tmp_path, "GHOST=1 npm run test:ui -- landing") == ["command -v npm"]
    assert _needs(tmp_path, "./scripts/e2e.sh --fast") == ["test -x ./scripts/e2e.sh"]
    assert _needs(tmp_path, "bash scripts/e2e.sh") == []
    assert detect.describe(tmp_path, "make -C iac/platform validate")["dry_run"] == "make -n -C iac/platform validate"
    assert detect.describe(tmp_path, "python3 -m pytest tests/e2e")["dry_run"] == "python3 -m pytest tests/e2e --collect-only -q"
    assert detect.describe(tmp_path, "pytest tests/e2e -q")["dry_run"] == "pytest tests/e2e -q --collect-only -q"


def test_a_command_that_cannot_be_read_gets_no_runner_check(tmp_path):
    # Each of these is valid shell in which a word after an operator is not a program the check must have.
    for cmd in ("f() { make x; }; f",                       # a function the command defines
                "make e2e || (docker logs x; exit 1)",       # a branch that runs only on failure
                "if [ -f x ]; then make a; else npm test; fi",
                "case $X in a) make a;; esac",
                "cat <<EOF | sh\nmake x\nEOF",
                "echo 'unterminated"):
        assert _needs(tmp_path, cmd) == [], cmd
    # A program the command tests for before using it may be absent.
    assert _needs(tmp_path, "command -v nvm >/dev/null && nvm use; npm test") == ["command -v npm"]
    assert _needs(tmp_path, "$(which python3) -m pytest") == []
    assert _needs(tmp_path, "make e2e >out.log 2>&1") == ["command -v make"]
    # After a cd, a relative path is not one from the check's directory.
    assert _needs(tmp_path, "cd web && ./run.sh") == []


def test_what_goes_into_command_v_is_one_quoted_word(tmp_path):
    for cmd in (FINDER_CMD, "{ make e2e; }", "make e2e | tee out.log", "for d in a b; do (cd $d && go test ./...); done"):
        for n in _needs(tmp_path, cmd):
            assert re.fullmatch(r"command -v [\w.+-]+", n), (cmd, n)


def test_ordinary_words_do_not_ask_for_a_docker_daemon(tmp_path):
    d = tmp_path / "tests" / "e2e"
    d.mkdir(parents=True)
    (d / "notes.md").write_text("This kind of check does not compose well.\nKIND=quick\nWe decompose the request first.\n")
    (d / "test_x.py").write_text("def test_kind():\n    assert compose(1) == 1\n")
    assert "docker info" not in _needs(tmp_path, "pytest tests/e2e -q")
    assert "docker info" not in _needs(tmp_path, "go test ./tests/e2e/...")
    for text in ("docker compose up -d\n", "docker-compose -f ci.yml up\n", "kind create cluster --name e2e\n",
                 "from testcontainers.postgres import PostgresContainer\n", "compose up --wait\n", "podman run x\n"):
        (d / "run.sh").write_text(text)
        assert "docker info" in _needs(tmp_path, "pytest tests/e2e -q"), text
    (d / "run.sh").unlink()
    assert "docker info" in _needs(tmp_path, "docker compose up -d && pytest tests/e2e -q")


def test_installed_dependencies_and_caches_are_not_read_for_docker(tmp_path):
    d = tmp_path / "tests" / "e2e"
    for skipped in (".venv/lib/site-packages/docker", "__pycache__", "node_modules/dockerode", ".cache"):
        (d / skipped).mkdir(parents=True)
        (d / skipped / "x.py").write_text("import docker\n")
    (d / "test_x.py").write_text("def test_x():\n    pass\n")
    assert "docker info" not in _needs(tmp_path, "pytest tests/e2e -q")


def test_a_directory_the_command_only_moves_into_is_not_the_checks_definition(tmp_path):
    # `(cd plugins/forge && uv run pytest)` made every file of that plugin the definition,
    # and a prompt there that says "docker" asked a pytest suite for a Docker daemon.
    (tmp_path / "plugins" / "forge" / "prompts").mkdir(parents=True)
    (tmp_path / "plugins" / "forge" / "prompts" / "spec.md").write_text("e.g. a docker compose stack, testcontainers\n")
    assert _needs(tmp_path, "(cd plugins/forge && uv run --with pytest pytest -q)") == ["command -v uv"]
    # A path the command names after the cd is read from where the command is by then.
    (tmp_path / "plugins" / "forge" / "tests").mkdir()
    (tmp_path / "plugins" / "forge" / "tests" / "test_stack.py").write_text("import testcontainers\n")
    assert "docker info" in _needs(tmp_path, "(cd plugins/forge && uv run pytest tests/test_stack.py)")
    # A script the command runs is part of the check.
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "e2e.sh").write_text("#!/bin/sh\ndocker compose up\n")
    assert "docker info" in _needs(tmp_path, "bash scripts/e2e.sh")
