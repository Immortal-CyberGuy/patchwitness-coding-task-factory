"""Record the versions in the exact image that passed the upstream suite."""
import argparse
import importlib.metadata
import json
from pathlib import Path
import platform
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from task_factory.storage import read_json, write_json
from task_factory.verify import checked_run


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--baseline", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    base = read_json(args.baseline)
    if base["status"] != "passed" or args.out.exists():
        raise ValueError("A passed baseline and a fresh output path are required")
    probe = """
import importlib.metadata as m, json, os, platform, subprocess
print(json.dumps(dict(
    python=platform.python_version(), platform=platform.platform(),
    deps={n:m.version(n) for n in ("click","pytest","iniconfig","packaging","pluggy","pygments","flit_core")},
    head=subprocess.check_output(["git","rev-parse","HEAD"], text=True).strip(),
    git=subprocess.check_output(["git","--version"], text=True).strip(),
    pager=subprocess.check_output(["dpkg-query","-W","-f=${Version}","less"], text=True).strip(),
    interfaces=sorted(os.listdir("/sys/class/net")))))
"""
    observed = json.loads(checked_run(["docker", "run", "--rm", "--network", "none", base["image"], "python", "-c", probe]))
    assert observed["head"] == base["base_commit"] and observed["interfaces"] == ["lo"]
    write_json(args.out, {"host": platform.platform(), "harbor": importlib.metadata.version("harbor"),
               "compose": checked_run(["docker", "compose", "version", "--short"]).strip(),
               "docker_server": checked_run(["docker", "version", "--format", "{{.Server.Version}}"]).strip(),
               "image": base["image"], "container": observed})


if __name__ == "__main__":
    main()
