"""Versioned tool contracts for the investigation agent.

A tool is a small, typed wrapper around an existing WellLoop service. Every tool
declares:

- a stable name and version,
- an access class (``read``, ``proposal`` or ``write``),
- a JSON-schema subset for its arguments,
- a row/time budget,
- and a handler that takes the store, the person id and validated arguments.

Tools never receive model-authored Cypher without validation, and nothing here
mutates the store unless the access class says ``write`` (no such tool exists
yet; experiment creation arrives with the approved-action phase).
"""
from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any, Callable, Literal

Access = Literal["read", "proposal", "write"]

_ACCESS = {"read", "proposal", "write"}
_TYPES = {
    "string": str,
    "integer": int,
    "number": (int, float),
    "boolean": bool,
    "array": list,
    "object": dict,
}


class ToolError(Exception):
    """Base class for tool failures that should become structured errors."""


class ToolValidationError(ToolError):
    """The caller passed arguments the tool's schema does not allow."""


@dataclass(frozen=True)
class ToolSpec:
    name: str
    version: str
    access: Access
    description: str
    input_schema: dict[str, Any]
    handler: Callable[[Any, str, dict], dict]
    max_rows: int = 200
    timeout_s: float = 8.0


_REGISTRY: dict[str, ToolSpec] = {}


def register(spec: ToolSpec) -> ToolSpec:
    if spec.access not in _ACCESS:
        raise ValueError(f"{spec.name}: access must be one of {sorted(_ACCESS)}")
    if spec.name in _REGISTRY:
        raise ValueError(f"duplicate tool: {spec.name}")
    _REGISTRY[spec.name] = spec
    return spec


def get(name: str) -> ToolSpec | None:
    return _REGISTRY.get(name)


def connection(store: Any) -> Any:
    """Accept either the app's ``Store`` wrapper or a raw Relate connection."""
    return getattr(store, "_conn", store)


def names() -> list[str]:
    return sorted(_REGISTRY)


def catalog() -> list[dict[str, Any]]:
    """The contract the planner and the model are allowed to see."""
    return [
        {
            "name": spec.name,
            "version": spec.version,
            "access": spec.access,
            "description": spec.description,
            "arguments": spec.input_schema,
            "maxRows": spec.max_rows,
        }
        for spec in sorted(_REGISTRY.values(), key=lambda item: item.name)
    ]


def _check_type(tool: str, field: str, value: Any, expected: str) -> None:
    py_type = _TYPES.get(expected)
    if py_type is None:
        return
    if expected == "integer" and isinstance(value, bool):
        raise ToolValidationError(f"{tool}.{field} must be an integer")
    if not isinstance(value, py_type):
        raise ToolValidationError(f"{tool}.{field} must be {expected}")


def fetch_rows(store: Any, cypher: str, params: dict | None = None) -> list[dict]:
    """Normalise a Store or a raw Relate connection into a list of dict rows."""
    result = store.execute(cypher, params or {})
    if isinstance(result, list):
        return result
    fetched = result.fetchall() if hasattr(result, "fetchall") else list(result)
    return [dict(row) for row in fetched]


def validate_args(spec: ToolSpec, args: dict[str, Any]) -> dict[str, Any]:
    """Validate a JSON-schema subset: object, properties, required, enums."""
    schema = spec.input_schema or {}
    if schema.get("type", "object") != "object":
        raise ToolValidationError(f"{spec.name}: input schema must describe an object")
    if not isinstance(args, dict):
        raise ToolValidationError(f"{spec.name}: arguments must be an object")

    properties = schema.get("properties") or {}
    if schema.get("additionalProperties") is False:
        unknown = sorted(set(args) - set(properties))
        if unknown:
            raise ToolValidationError(f"{spec.name}: unknown argument(s) {', '.join(unknown)}")
    for key in schema.get("required") or []:
        if key not in args:
            raise ToolValidationError(f"{spec.name}.{key} is required")

    clean: dict[str, Any] = {}
    for key, value in args.items():
        rule = properties.get(key)
        if not rule or value is None:
            continue
        _check_type(spec.name, key, value, rule.get("type", "string"))
        allowed = rule.get("enum")
        if allowed and value not in allowed:
            raise ToolValidationError(f"{spec.name}.{key} must be one of {allowed}")
        if "minimum" in rule and value < rule["minimum"]:
            raise ToolValidationError(f"{spec.name}.{key} must be >= {rule['minimum']}")
        if "maximum" in rule and value > rule["maximum"]:
            raise ToolValidationError(f"{spec.name}.{key} must be <= {rule['maximum']}")
        clean[key] = value
    return clean


def invoke(
    name: str, store: Any, person_id: str, args: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Run one tool and always return a structured result."""
    started = time.perf_counter()
    spec = get(name)
    if spec is None:
        return {
            "ok": False,
            "tool": name,
            "version": None,
            "access": None,
            "error": f"unknown tool: {name}",
            "ms": 0.0,
        }
    reason = ""
    try:
        clean = validate_args(spec, args or {})
        data = spec.handler(store, person_id, clean)
        return {
            "ok": True,
            "tool": spec.name,
            "version": spec.version,
            "access": spec.access,
            "data": data,
            "ms": round((time.perf_counter() - started) * 1000, 2),
        }
    except ToolValidationError as error:
        reason = str(error)
    except Exception as error:  # noqa: BLE001 - tools must not crash the workflow
        reason = f"{type(error).__name__}: {error}"[:240]
    return {
        "ok": False,
        "tool": name,
        "version": spec.version,
        "access": spec.access,
        "error": reason,
        "ms": round((time.perf_counter() - started) * 1000, 2),
    }


# Register the built-in tools on import.
from . import (  # noqa: E402,F401
    evidence_tools,
    experiment_tools,
    graph_tools,
    memory_tools,
    retrieval_tools,
)
