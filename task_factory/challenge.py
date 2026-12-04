"""Generate and grade a fresh task after recording the generator commitment."""
import secrets
import time

from .generator import generate, generator_digest
from .demonstrate import contrast
from .replay import frozen, reserve
from .storage import read_json, utc, write_json
from .verify import verify


def challenge(repo, primary, out, seed, engine):
    frozen(primary, "ordered-events")
    manifest = read_json(primary / "manifest.json")
    digest = generator_digest()
    if digest != manifest["generator_digest"]:
        raise ValueError("The generator differs from the version that produced the primary portfolio")
    if seed is not None and (seed < 1 or seed % 2 == 0):
        raise ValueError("For the retain-versus-collapse demonstration choose a positive odd seed")
    out = reserve(out, primary)
    write_json(out / "commitment.json", {"recorded_at": utc(), "generator_digest": digest,
               "base_commit": manifest["base_commit"], "upstream_screened": manifest["upstream_screened"]})
    origin = "reviewer supplied"
    if seed is None:
        seed = secrets.randbits(31) * 2 + 1
        origin = "OS random draw from odd seeds after generator commitment"
    trace = {"seed": seed, "source": origin, "drawn_at": utc(), "engine": engine, "status": "generating",
             "family": "ordered-events", "generator_digest": digest}
    write_json(out / "decision.json", trace)
    start = time.monotonic()
    try:
        build = generate(repo, out / "candidate", seed, ["ordered-events"], manifest["upstream_screened"])
        trace["generation_seconds"] = round(time.monotonic() - start, 3)
        trace["package_digest"] = build["tasks"][0]["package_digest"]
        trace["status"] = "verifying"
        write_json(out / "decision.json", trace)
        comparison = contrast(primary, out / "candidate", out / "comparison")
        measured = verify(out / "candidate", out / "controls", engine, 2, 1)
        trace.update(comparison=comparison["status"], controls=measured["status"],
                     status="passed" if comparison["status"] == measured["status"] == "passed" else "failed")
    except Exception as exc:
        trace.update(status="invalid", error=str(exc))
        raise
    finally:
        trace["elapsed_seconds"] = round(time.monotonic() - start, 3)
        write_json(out / "decision.json", trace)
    return trace
