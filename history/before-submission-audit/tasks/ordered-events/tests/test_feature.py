import json
from pathlib import Path

import pytest

from feature_fixture import observe


CASES = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("case", CASES, ids=[item["id"] for item in CASES])
def test_behavior(case):
    for step, actual in zip(case["steps"], observe(case["steps"]), strict=True):
        expected = step["expect"]
        measured = {key: actual.get(key) for key in expected}
        assert measured == expected, {"rule": case["rule"], "input": step, "observed": actual}
