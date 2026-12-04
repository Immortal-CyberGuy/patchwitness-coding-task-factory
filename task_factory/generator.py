"""Generate standalone Harbor packages and separately stored audit controls."""
import ast
from pathlib import Path
import subprocess
import time

from . import BASE, HARBOR, UPSTREAM
from .cases import build_cases
from .compiler import compile_patch
from .contracts import FAMILIES, instruction, make_contract
from .storage import git, pack_revision, put, read_json, sha_file, tree_digest, utc, write_json


HERE = Path(__file__).parent
TEMPLATES = HERE / "templates"
SYMBOLS = {"source-flags": "SourceAwareCommand", "alias-warning": "deprecated_aliases",
           "ordered-events": "record_option_order", "batch-prompts": "allow_option_prompts",
           "context-choices": "ContextChoice"}
NEIGHBORS = {
    "source-flags": "ParameterSource arbitrates a single parameter. The requested group resolves different destination names together.",
    "alias-warning": "The ordinary deprecated setting covers a whole parameter. The requested warning tracks the consumed long spelling.",
    "ordered-events": "Parser order is internal. The new public history pairs repeated parameters with the value of each occurrence.",
    "batch-prompts": "prompt_required is an option-level rule. The proposed context controls automatic prompts for a command and its descendants.",
    "context-choices": "Choice materializes an iterable on construction. The requested provider links conversion and completion to the current context.",
}

DOCKERFILE = """FROM python:3.12-bookworm@sha256:5f0cc9bc924d72614831d2b1575de5d7c4114609a0d42ca60dfc2f0abca10dd6
ENV PIP_DISABLE_PIP_VERSION_CHECK=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY click.pack /tmp/click.pack
RUN git init -q && git index-pack --stdin < /tmp/click.pack && echo BASE_SHA > .git/shallow && git checkout -q --detach BASE_SHA && rm /tmp/click.pack
RUN python -m pip install --no-cache-dir pytest==9.0.2 iniconfig==2.3.0 packaging==26.0 pluggy==1.6.0 pygments==2.20.0 flit_core==3.12.0 && python -m pip install --no-build-isolation --no-deps -e .
RUN sed -i 's|http://deb.debian.org|https://deb.debian.org|g' /etc/apt/sources.list.d/debian.sources && apt-get update && apt-get install -y --no-install-recommends less=590-2.1~deb12u2 && rm -rf /var/lib/apt/lists/*
ENV PYTHONPATH=/app/src PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
"""
SHELL_VERIFY = "#!/bin/bash\nset -eu\nexec python /tests/grade.py --repo /app --tests /tests --log-dir /logs/verifier\n"
SHELL_SOLVE = "#!/bin/bash\nset -eu\ncd /app\ngit apply --whitespace=nowarn /solution/reference.patch\n"
TOML = '''schema_version = "1.4"

[metadata]
name = "{key}"
base_commit = "{base}"
repository = "{url}"
license = "BSD-3-Clause"
generator = "Team Maggi Coding Task Factory"

[verifier]
timeout_sec = 300.0

[agent]
timeout_sec = 900.0

[environment]
build_timeout_sec = 900.0
network_mode = "no-network"
'''


def source_at(repo, rev, path):
    return git(repo, "show", f"{rev}:{path}").decode("utf-8")


def selected_regressions(repo, base, family):
    relevant = {
        "source-flags": ("test_aliases_for_flags", "test_flag_default_map", "test_multiple_flag_default",
                         "test_parameter_source_during_eager_callback"),
        "alias-warning": ("test_deprecated_prompt", "test_deprecated_required", "test_aliases_for_flags"),
        "ordered-events": ("test_multiple_required", "test_multiple_envvar", "test_parser_collects_prefixes"),
        "batch-prompts": ("test_callback_validates_prompt", "test_deprecated_prompt", "test_choices_list_in_prompt"),
        "context-choices": ("test_type_choice", "test_choice_special_characters", "test_choice_conflicting_prefix"),
    }
    nodes = []
    for filename in family.regressions:
        path = "tests/" + filename
        module = ast.parse(source_at(repo, base, path))
        candidates = [f.name for f in module.body if isinstance(f, ast.FunctionDef)
                      and f.name.startswith("test_") and not f.decorator_list]
        if not candidates:
            raise ValueError("No stable standalone nodes in " + path)
        preferred = [name for name in relevant[family.key] if name in candidates]
        selected = list(dict.fromkeys(preferred + candidates))[:4]
        nodes.extend(f"{path}::{name}" for name in selected)
    return nodes


def scan_revision(repo, rev, family):
    src = source_at(repo, rev, "src/click/" + family.source)
    if family.anchor not in src:
        raise ValueError(f"Upstream capability anchor missing for {family.key} at {rev}")
    symbol = SYMBOLS[family.key]
    probe = subprocess.run(["git", "-C", str(repo), "grep", "-l", "-F", symbol, rev, "--", "src/click/*.py"],
                           capture_output=True)
    if probe.returncode == 0:
        raise ValueError(f"Candidate API {symbol} already occurs at {probe.stdout.decode().strip()}")
    if probe.returncode != 1:
        raise RuntimeError(probe.stderr.decode(errors="replace"))
    return {"revision": rev, "nearest_file": "src/click/" + family.source,
            "anchor": family.anchor, "anchor_line": src[:src.index(family.anchor)].count("\n") + 1,
            "public_symbol_checked": symbol, "found_existing_public_symbol": False}


def generator_digest():
    import hashlib
    h = hashlib.sha256()
    inputs = [HERE / name for name in ("__init__.py", "cases.py", "compiler.py", "contracts.py", "generator.py", "storage.py")]
    for p in sorted(inputs + list(TEMPLATES.glob("*.py"))):
        h.update(p.relative_to(HERE).as_posix().encode() + b"\0" + p.read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()


def build_task(root, family, seed, sources, pack, repo, upstream, base):
    c = make_contract(family, seed)
    tasks = root / "tasks" / family.key
    audit = root / "audit" / family.key
    audit.mkdir(parents=True, exist_ok=True)
    scan = {"baseline": scan_revision(repo, base, family), "upstream": scan_revision(repo, upstream, family),
            "neighbor_analysis": NEIGHBORS[family.key], "demand": family.demand,
            "limit": "Source/API screen plus documented behavior comparison. Executable baseline evidence is recorded by verify."}
    write_json(audit / "novelty.json", scan)
    write_json(audit / "contract.json", c)
    tests = tasks / "tests"
    features = build_cases(c)
    write_json(tests / "cases.json", features)
    f2p = [f"test_feature.py::test_behavior[{case['id']}]" for case in features]
    write_json(tests / "fail_to_pass.json", f2p)
    write_json(tests / "pass_to_pass.json", selected_regressions(repo, base, family))
    for name in ("test_feature.py", "grade.py"):
        put(tests / name, (TEMPLATES / name).read_text(encoding="utf-8"))
    put(tests / "feature_fixture.py", (TEMPLATES / "fixture_common.py").read_text(encoding="utf-8") + "\n\n"
        + (TEMPLATES / (family.key + ".py")).read_text(encoding="utf-8"))
    put(tests / "test.sh", SHELL_VERIFY)
    put(tasks / "instruction.md", instruction(c))
    put(tasks / "task.toml", TOML.format(key=family.key, base=base, url=UPSTREAM))
    put(tasks / "environment/Dockerfile", DOCKERFILE.replace("BASE_SHA", base))
    (tasks / "environment/click.pack").write_bytes(pack)
    put(tasks / "solution/solve.sh", SHELL_SOLVE)
    for executable in (tests / "test.sh", tasks / "solution/solve.sh"):
        executable.chmod(0o755)
    for mode in ("reference", "alternate", "fault-a", "fault-b"):
        target = tasks / "solution/reference.patch" if mode == "reference" else audit / (mode + ".patch")
        put(target, compile_patch(sources, c, mode))
    return {"family": family.key, "policy": c["rules"][0], "seed": seed, "feature_count": len(f2p),
            "package_digest": tree_digest(tasks), "control_digests": {p.stem: sha_file(p) for p in audit.glob("*.patch")},
            "controls_origin": "Built-in comparator and synthetic faults share the factory author. External blinded controls can be assessed separately."}


def generate(repo, out, seed, families, upstream_ref="origin/main"):
    repo, out = repo.resolve(), out.resolve()
    if out.exists():
        raise ValueError(f"Output already exists: {out}. Choose a fresh path or replay it with verify.")
    if out.is_relative_to(repo):
        raise ValueError("Output must be outside the pristine starting repository")
    if git(repo, "rev-parse", "HEAD").decode().strip() != BASE or git(repo, "status", "--porcelain").strip():
        raise ValueError(f"A clean checkout at {BASE} is required")
    upstream = git(repo, "rev-parse", "--verify", upstream_ref + "^{commit}").decode().strip()
    if len(set(families)) != len(families) or not families:
        raise ValueError("Choose one or more distinct families")
    src_names = ["__init__.py", "core.py", "parser.py", "types.py"]
    sources = {name: source_at(repo, BASE, "src/click/" + name) for name in src_names}
    pack = pack_revision(repo, BASE)
    out.parent.mkdir(parents=True, exist_ok=True)
    # An exclusive directory reservation prevents two invocations interleaving.
    # Readers require a committed manifest. Interrupted attempts remain inspectable.
    out.mkdir()
    started = time.monotonic()
    journal = {"created_at": utc(), "repository": UPSTREAM, "base_commit": BASE, "upstream_screened": upstream,
               "harbor": HARBOR, "seed": seed, "generator_digest": generator_digest(), "engine": "deterministic contract compiler",
               "model_calls": 0, "generation_cost_usd": 0, "tasks": [], "status": "generating"}
    write_json(out / "manifest.json", journal)
    try:
        for key in families:
            journal["tasks"].append(build_task(out, FAMILIES[key], seed, sources, pack, repo, upstream, BASE))
            write_json(out / "manifest.json", journal)
        journal["status"] = "generated"
        journal["finished_at"] = utc()
        journal["build_seconds"] = round(time.monotonic() - started, 3)
        write_json(out / "manifest.json", journal)
    except Exception as exc:
        journal.update(status="rejected", error=str(exc))
        write_json(out / "manifest.json", journal)
        raise RuntimeError(f"Generation stopped; audit retained at {out}: {exc}") from exc
    return journal
