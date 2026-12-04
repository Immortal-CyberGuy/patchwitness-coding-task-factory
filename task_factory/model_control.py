"""Collect one blinded response. This command never executes model-written code."""
import ast
import difflib
import json
import os
from pathlib import PurePosixPath
import re
import urllib.request

from . import BASE
from .storage import git, put, read_json, sha_file, utc, write_json


SNIPPETS = {
    "source-flags": {"core": ["Command.parse_args", "Command.invoke", "Context.get_parameter_source", "ParameterSource"]},
    "alias-warning": {"parser": ["_OptionParser._match_long_opt", "_Option.process", "_OptionParser.add_option"],
                      "core": ["Option.add_to_parser", "Option.handle_parse_result"]},
    "ordered-events": {"core": ["Context.__init__", "Command.parse_args"], "parser": ["_Option.process"]},
    "batch-prompts": {"core": ["Context.__init__", "Option.consume_value", "Option.prompt_for_value",
                               "Parameter.process_value", "Parameter.consume_value", "Parameter.value_is_missing"]},
    "context-choices": {"types": ["Choice.convert", "Choice.shell_complete", "ParamType.fail"],
                        "shell_completion": ["CompletionItem"]},
}


def snippets(repo, family):
    pieces = []
    for module, names in SNIPPETS[family].items():
        path = "src/click/" + module + ".py"
        source = git(repo, "show", BASE + ":" + path).decode()
        tree = ast.parse(source)
        blocks = {}
        for cls in tree.body:
            if isinstance(cls, ast.ClassDef):
                blocks[cls.name] = cls
                blocks.update({cls.name + "." + m.name: m for m in cls.body if isinstance(m, ast.FunctionDef)})
        for name in names:
            if name in blocks:
                pieces.append(path + " " + name + "\n" + ast.get_source_segment(source, blocks[name]))
    init = git(repo, "show", BASE + ":src/click/__init__.py").decode()
    return "\n\n".join(pieces) + "\n\nsrc/click/__init__.py\n" + init


MODULE_GUIDANCE = {
    "source-flags": "For this response put SourceAwareCommand in a NEW src/click/source_groups.py module and append an export in __init__.py. Leave core.py unchanged. Forward *args and **kwargs to Command after consuming exclusive_groups.",
    "alias-warning": "For this response put AliasOption in a NEW src/click/retired_option.py module and append an export in __init__.py. Leave core.py unchanged. Forward *args and **kwargs to Option after consuming deprecated_aliases. You may edit parser.py to observe the matched spelling.",
    "context-choices": "Place the new ParamType in its own module and append its export in __init__.py.",
    "ordered-events": "Expose the context keyword explicitly in Context.__init__. Inspect the supplied Command.parse_args parse result for per-occurrence order and independently accumulated option values. Use a unique source anchor, including adjacent lines where needed.",
}


def render_edits(repo, edits):
    originals, changed = {}, {}
    if not isinstance(edits, list) or not edits:
        raise ValueError("Model supplied no source edits")
    for edit in edits:
        path = PurePosixPath(edit["path"])
        if len(path.parts) != 3 or path.parts[:2] != ("src", "click") or not re.fullmatch(r"[a-zA-Z_]\w*\.py", path.name):
            raise ValueError("Only Python source files directly under src/click are supported")
        name = path.as_posix()
        if name not in changed:
            target = repo.joinpath(*path.parts)
            originals[name] = target.read_text(encoding="utf-8") if target.is_file() else None
            changed[name] = originals[name] or ""
        before, after = edit["before"], edit["after"]
        if not isinstance(before, str) or not isinstance(after, str):
            raise ValueError("Edit text must be a string")
        if not before:
            changed[name] += after
        elif changed[name].count(before) == 1:
            changed[name] = changed[name].replace(before, after, 1)
        else:
            raise ValueError("Search text did not match exactly once in " + name)
    patch = []
    for name, new in sorted(changed.items()):
        old = originals[name]
        new = new.rstrip("\n") + "\n"
        ast.parse(new, filename=name)
        if new == old:
            continue
        patch.append(f"diff --git a/{name} b/{name}\n")
        if old is None:
            patch.append("new file mode 100644\n")
        patch.extend(difflib.unified_diff((old or "").splitlines(True), new.splitlines(True),
                                          fromfile="a/" + name if old is not None else "/dev/null", tofile="b/" + name))
    if not patch:
        raise ValueError("Candidate left the checkout unchanged")
    return "".join(patch)


def public_input(handoff):
    receipt = read_json(handoff / "receipt.json")
    repo = handoff / "click"
    instructions = handoff / "instruction.md"
    if (receipt["instruction_digest"] != sha_file(instructions) or receipt["baseline"] != BASE
        or git(repo, "rev-parse", "HEAD").decode().strip() != BASE or git(repo, "status", "--porcelain").strip()):
        raise ValueError("Provide an unmodified solver handoff")
    family = receipt["family"]
    return receipt, repo, (instructions.read_text(encoding="utf-8") + "\n" + MODULE_GUIDANCE.get(family, "")
                            + "\n\n" + snippets(repo, family))


def save_pair(folder, repo, record, control):
    for label, edits, reason in (("correct", control["edits"], control["rationale"]),
                                 ("fault", control["edits"] + control["mutation"], control["fault_rationale"])):
        patch = folder / label / "candidate.patch"
        put(patch, render_edits(repo, edits))
        write_json(patch.parent / "capture.json", {**record, "expected": label, "status": "captured",
                   "rationale": reason, "patch_digest": sha_file(patch)})


def collect(handoff, out, model, kind, also=None):
    receipt, repo, public = public_input(handoff)
    inputs = [(receipt, repo, public)]
    if also:
        inputs.append(public_input(also))
        if kind != "pair" or inputs[1][0]["family"] == receipt["family"]:
            raise ValueError("A shared request needs two distinct public contracts and pair mode")
    if not re.fullmatch(r"gemini-[a-zA-Z0-9.\-]+", model):
        raise ValueError("Supply a supported Gemini model identifier")
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        raise ValueError("GEMINI_API_KEY is required for this optional command")
    roles = {
        "correct": "Implement all public requirements.",
        "fault": "Implement a plausible near miss with one subtle, observable error. Name the exact broken public rule and a witness in your rationale. Keep the rest working.",
        "pair": "Produce a complete solution. Separately supply one small mutation of YOUR OWN solution that violates one public rule while keeping all other behavior functional. Give the exact public input and expected wrong output in fault_rationale. The mutation will be applied after your correct edits. Return mutation as an array of edits in the same format.",
    }
    role = roles[kind]
    prompt = (role + "\nYou see public instructions and excerpts from the original Click library. "
              "Return a JSON object with rationale (string) and edits (array). Each edit has path, before, after. "
              "Use an exact unique before substring; an empty before appends, including in a new file. "
              "Only edit src/click/*.py. Preserve indentation and existing class boundaries. Place new public "
              "subclasses in new modules or append them at file scope. Export new classes in __init__.py. "
              "No tests, shell commands, file access or external tools.\n\n"
              + "\n\n".join("TASK " + r["family"] + "\n" + data for r, _, data in inputs))
    if also:
        prompt += "\nKeep the two independent tasks on separate unmodified checkouts. Return a JSON object keyed by the two TASK names. Each value contains its own edits, rationale, mutation and fault_rationale."
    out.mkdir(parents=True, exist_ok=False)
    put(out / "prompt.txt", prompt)
    record = {"started": utc(), "requested_model": model, "expected": kind, "family": receipt["family"],
              "package_digest": receipt["package_digest"], "prompt_sha256": sha_file(out / "prompt.txt"),
              "grader_feedback": False, "request_count": 1, "status": "requesting"}
    write_json(out / "capture.json", record)
    change = {"type": "OBJECT", "properties": {field: {"type": "STRING"} for field in ("path", "before", "after")},
              "required": ["path", "before", "after"]}
    schema = {"type": "OBJECT", "properties": {"rationale": {"type": "STRING"},
              "edits": {"type": "ARRAY", "items": change}}, "required": ["rationale", "edits"]}
    if kind == "pair":
        schema["properties"].update(mutation={"type": "ARRAY", "items": change}, fault_rationale={"type": "STRING"})
        schema["required"] += ["mutation", "fault_rationale"]
    if also:
        schema = {"type": "OBJECT", "properties": {r["family"]: schema for r, _, _ in inputs},
                  "required": [r["family"] for r, _, _ in inputs]}
    config = {"responseMimeType": "application/json", "responseSchema": schema, "maxOutputTokens": 12288}
    if model.startswith("gemini-3"):
        config["thinkingConfig"] = {"thinkingLevel": "LOW"}
    elif model.startswith("gemini-2.5"):
        config["thinkingConfig"] = {"thinkingBudget": 1024}
    payload = {"contents": [{"role": "user", "parts": [{"text": prompt}]}], "generationConfig": config}
    write_json(out / "generation-config.json", config)
    req = urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/models/" + model + ":generateContent",
                                 data=json.dumps(payload).encode(), headers={"x-goog-api-key": key, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=240) as response:
            data = json.load(response)
        text = "".join(part.get("text", "") for part in data["candidates"][0]["content"]["parts"] if not part.get("thought"))
        put(out / "response.json", text)
        record.update(model_version=data.get("modelVersion"), usage=data.get("usageMetadata"),
                      finish_reason=data["candidates"][0].get("finishReason"), response_id=data.get("responseId"))
        control = json.loads(text)
        if also:
            record["tasks"] = {}
            for r, original, _ in inputs:
                family = r["family"]
                try:
                    save_pair(out / family, original, {**record, "family": family, "package_digest": r["package_digest"]}, control[family])
                    record["tasks"][family] = "captured"
                except (KeyError, TypeError, ValueError, SyntaxError) as exc:
                    record["tasks"][family] = str(exc)
            record["status"] = "captured" if all(v == "captured" for v in record["tasks"].values()) else "invalid_response"
        elif kind == "pair":
            save_pair(out, repo, record, control)
            record.update(status="captured")
        else:
            put(out / "candidate.patch", render_edits(repo, control["edits"]))
            record.update(status="captured", rationale=control["rationale"], patch_digest=sha_file(out / "candidate.patch"))
    except (OSError, ValueError, KeyError, IndexError, TypeError, SyntaxError) as exc:
        record.update(status="unavailable" if isinstance(exc, OSError) else "invalid_response", error=str(exc))
    write_json(out / "capture.json", record)
    return record
