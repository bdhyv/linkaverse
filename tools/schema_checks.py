"""Offline checks for the limited JSON Schema vocabulary used by Linkaverse.

This is not a general Draft 2020-12 implementation. Reject new assertions
until the repository gate supports them. `format` is annotation-only in
the default dialect; references may only use named definitions from the
current schema or a previously loaded local schema. Never fetch a URL.
"""

from __future__ import annotations

import json
import math
import re


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def _invalid_number(_):
    raise ValueError("non-finite JSON number")


def _float(raw):
    value = float(raw)
    if not math.isfinite(value):
        raise ValueError("number outside floating point range")
    return value


def parse_json(raw):
    return json.loads(raw, object_pairs_hook=_object, parse_constant=_invalid_number, parse_float=_float)


def read_json(path):
    return parse_json(path.read_text(encoding="utf-8"))


TYPES = {dict: "object", list: "array", str: "string", int: "integer", bool: "boolean",
         type(None): "null", float: "number"}
KEYWORDS = {
    "$schema", "$id", "$defs", "$ref", "title", "description", "default", "format",
    "type", "const", "enum", "minimum", "maximum", "minLength", "pattern", "minItems",
    "items", "required", "properties", "additionalProperties", "propertyNames",
}


class Schema:
    def __init__(self, root, dependencies=()):
        if not isinstance(root, dict) or not isinstance(root.get("$defs", {}), dict):
            raise ValueError("expected schema object with object definitions")
        self.dependencies = {schema.root["$id"]: schema for schema in dependencies}
        self.defs = root.get("$defs", {})
        self.root = root
        self._inspect(root, ())

    def _definition(self, ref):
        if not isinstance(ref, str):
            raise ValueError("expected a string schema reference")
        uri, sep, key = ref.partition("#/$defs/")
        schema = self.dependencies.get(uri) if uri else self
        if not sep or not schema or key not in schema.defs:
            raise ValueError(f"unsupported or missing schema reference {ref}")
        return schema, schema.defs[key]

    def _inspect(self, rule, stack):
        if not isinstance(rule, dict):
            raise ValueError("expected schema object")
        unknown = rule.keys() - KEYWORDS
        if unknown:
            raise ValueError(f"unsupported schema keyword: {min(unknown)}")
        if "$ref" in rule:
            ref = rule["$ref"]
            if ref in stack:
                raise ValueError("recursive schema reference")
            schema, child = self._definition(ref)
            if schema is self:
                self._inspect(child, (*stack, ref))
        if "pattern" in rule:
            try:
                re.compile(rule["pattern"])
            except (TypeError, re.error) as exc:
                raise ValueError(f"invalid schema pattern: {exc}") from exc
        if "type" in rule:
            types = rule["type"] if isinstance(rule["type"], list) else [rule["type"]]
            if not types or any(t not in TYPES.values() for t in types):
                raise ValueError("unsupported schema type")
        for group in ("properties", "$defs"):
            if not isinstance(rule.get(group, {}), dict):
                raise ValueError(f"expected object for {group}")
            for child in rule.get(group, {}).values():
                self._inspect(child, stack)
        if "required" in rule and (not isinstance(rule["required"], list)
                                   or not all(isinstance(k, str) for k in rule["required"])):
            raise ValueError("expected array of required keys")
        if "enum" in rule and (not isinstance(rule["enum"], list) or not rule["enum"]):
            raise ValueError("expected nonempty enum array")
        for key in ("minLength", "minItems"):
            if key in rule and (type(rule[key]) is not int or rule[key] < 0):
                raise ValueError(f"expected nonnegative integer for {key}")
        for key in ("minimum", "maximum"):
            if key in rule and type(rule[key]) not in (int, float):
                raise ValueError(f"expected number for {key}")
        for key in ("propertyNames", "additionalProperties", "items"):
            if key in rule and not (key == "additionalProperties" and type(rule[key]) is bool):
                self._inspect(rule[key], stack)

    def errors(self, value, path="$"):
        yield from self._check(self.root, value, path)

    def _check(self, rule, value, path):
        if "$ref" in rule:
            schema, child = self._definition(rule["$ref"])
            yield from schema._check(child, value, path)
            if len(rule) == 1:
                return
        kind = TYPES[type(value)]
        if "type" in rule:
            types = rule["type"] if isinstance(rule["type"], list) else [rule["type"]]
            # Require integer syntax for portable coordinates (never true or 1.0).
            if kind not in types and not (kind == "integer" and "number" in types):
                yield f"{path}: expected {' or '.join(types)}, got {kind}"
                return
        if "const" in rule and (type(value) is not type(rule["const"]) or value != rule["const"]):
            yield f"{path}: expected constant {rule['const']!r}"
        if "enum" in rule and not any(type(v) is type(value) and v == value for v in rule["enum"]):
            yield f"{path}: value outside enum"
        if kind == "object":
            props = rule.get("properties", {})
            extra = rule.get("additionalProperties", True)
            for key in rule.get("required", []):
                if key not in value:
                    yield f"{path}: missing required key {key!r}"
            for key, child in value.items():
                loc = f"{path}.{key}"
                if "propertyNames" in rule:
                    yield from self._check(rule["propertyNames"], key, loc)
                if key in props:
                    yield from self._check(props[key], child, loc)
                elif extra is False:
                    yield f"{loc}: unexpected key"
                elif isinstance(extra, dict):
                    yield from self._check(extra, child, loc)
        elif kind == "array":
            if len(value) < rule.get("minItems", 0):
                yield f"{path}: too few items"
            if "items" in rule:
                for i, child in enumerate(value):
                    yield from self._check(rule["items"], child, f"{path}[{i}]")
        elif kind == "string":
            if len(value) < rule.get("minLength", 0):
                yield f"{path}: string too short"
            if "pattern" in rule:
                # Python's '$' also matches before a final newline; the JSON
                # Schema dialect expects these anchored IDs to end there.
                pattern = rule["pattern"]
                if pattern.endswith("$"):
                    pattern = pattern[:-1] + r"\Z"
                if not re.search(pattern, value):
                    yield f"{path}: does not match {rule['pattern']!r}"
        elif kind in ("integer", "number"):
            if value < rule.get("minimum", value) or value > rule.get("maximum", value):
                yield f"{path}: number outside permitted bounds"
