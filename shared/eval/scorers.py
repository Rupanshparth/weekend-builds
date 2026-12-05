"""Small generic scorer factories. Operate on dotted paths so they stay
task-agnostic — a build can also just write a plain scorer function."""
from typing import Any


def _get(obj: Any, path: str) -> Any:
    """Walk a dotted path (with optional [index]) through dicts/lists."""
    cur = obj
    for part in path.split("."):
        if "[" in part and part.endswith("]"):
            key, idx = part[:-1].split("[")
            cur = cur[key] if key else cur
            cur = cur[int(idx)]
        else:
            cur = cur[part]
    return cur


def field_equals(expected_path: str, actual_path: str | None = None, name: str | None = None,
                 normalize=None):
    """expected value lives at case["expected"].<expected_path>,
    actual value lives at prediction.<actual_path> (defaults to same path).
    normalize, if given, is applied to both values before comparing."""
    actual_path = actual_path or expected_path
    scorer_name = name or f"field_equals:{expected_path}"

    def scorer(case: dict, prediction: Any) -> dict:
        try:
            expected_val = _get(case["expected"], expected_path)
            actual_val = _get(prediction, actual_path)
        except (KeyError, IndexError, TypeError) as e:
            return {"name": scorer_name, "passed": False, "detail": f"path missing: {e}"}
        if normalize is not None:
            expected_val, actual_val = normalize(expected_val), normalize(actual_val)
        passed = expected_val == actual_val
        detail = "" if passed else f"expected {expected_val!r}, got {actual_val!r}"
        return {"name": scorer_name, "passed": passed, "detail": detail}

    return scorer


def field_in_tolerance(expected_path: str, actual_path: str | None = None, tolerance: float = 0.01, name: str | None = None):
    """Numeric comparison within absolute tolerance."""
    actual_path = actual_path or expected_path
    scorer_name = name or f"field_in_tolerance:{expected_path}"

    def scorer(case: dict, prediction: Any) -> dict:
        try:
            expected_val = float(_get(case["expected"], expected_path))
            actual_val = float(_get(prediction, actual_path))
        except (KeyError, IndexError, TypeError, ValueError) as e:
            return {"name": scorer_name, "passed": False, "detail": f"path missing or not numeric: {e}"}
        passed = abs(expected_val - actual_val) <= tolerance
        detail = "" if passed else f"expected {expected_val!r}, got {actual_val!r} (tol {tolerance})"
        return {"name": scorer_name, "passed": passed, "detail": detail}

    return scorer


def list_field_match(expected_path: str, actual_path: str | None = None, key: str = "id", name: str | None = None):
    """Compares two lists of dicts by a key field, order-independent."""
    actual_path = actual_path or expected_path
    scorer_name = name or f"list_field_match:{expected_path}"

    def scorer(case: dict, prediction: Any) -> dict:
        try:
            expected_list = _get(case["expected"], expected_path)
            actual_list = _get(prediction, actual_path)
        except (KeyError, IndexError, TypeError) as e:
            return {"name": scorer_name, "passed": False, "detail": f"path missing: {e}"}
        expected_keys = {item[key] for item in expected_list}
        actual_keys = {item[key] for item in actual_list}
        passed = expected_keys == actual_keys
        detail = "" if passed else f"missing {expected_keys - actual_keys}, extra {actual_keys - expected_keys}"
        return {"name": scorer_name, "passed": passed, "detail": detail}

    return scorer


def predicate(name: str, fn, required: bool = True):
    """Wrap fn(case, prediction) -> bool | (bool, detail) as a scorer.
    Use for one-off checks that don't read from a single field."""
    def scorer(case: dict, prediction: Any) -> dict:
        out = fn(case, prediction)
        passed, detail = out if isinstance(out, tuple) else (bool(out), "")
        return {"name": name, "passed": passed, "detail": "" if passed else detail, "required": required}

    return scorer


def informational(scorer):
    """Make any scorer non-blocking: shown in the report, doesn't fail the case."""
    def wrapped(case: dict, prediction: Any) -> dict:
        return {**scorer(case, prediction), "required": False}

    wrapped.__name__ = getattr(scorer, "__name__", "informational")
    return wrapped


def applies_when(condition, scorer, name: str | None = None):
    """Only score cases where condition(case) is true; others are skipped with a
    passing, non-blocking placeholder so they don't dilute the scorer's pass rate
    (the report drops 'skipped' rows)."""
    def wrapped(case: dict, prediction: Any) -> dict:
        if not condition(case):
            return {"name": name or "skipped", "passed": True, "detail": "", "skipped": True, "required": False}
        out = scorer(case, prediction)
        return {**out, "name": name or out["name"]}

    return wrapped
