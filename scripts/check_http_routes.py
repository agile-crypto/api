#!/usr/bin/env python3
"""Fail on HTTP route clashes in the api protos (api#7).

A route clash is two google.api.http routes with the same HTTP method whose
path templates both match at least one concrete URL. Which RPC serves such a
URL then depends on the gateway's registration order, not on the contract.

Input is the JSON image written by `buf build --exclude-imports -o image.json`
in api/proto; the checker never parses .proto text.

Usage: python3 -B scripts/check_http_routes.py <image.json>
Exit codes: 0 no clash, 1 at least one clash, 2 usage error, unreadable image,
no HTTP rules at all, or a rule or template that cannot be parsed (fail closed).
"""

from __future__ import annotations

import functools
import json
import re
import sys
from dataclasses import dataclass
from typing import Optional

HTTP_METHODS = ("get", "put", "post", "delete", "patch")

# Template grammar from google/api/http.proto:
#   Template = "/" Segments [ Verb ] ;
#   Segments = Segment { "/" Segment } ;
#   Segment  = "*" | "**" | LITERAL | Variable ;
#   Variable = "{" FieldPath [ "=" Segments ] "}" ;
#   Verb     = ":" LITERAL ;
LITERAL_RE = re.compile(r"[A-Za-z0-9._~%!$&'()+,;=@-]+")
FIELD_PATH_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)*")

STAR = ("*",)
DSTAR = ("**",)
# Placeholder for a segment matched only by wildcards in an example URL.
EXAMPLE_SEGMENT = "x"


class TemplateError(ValueError):
    """A path template the checker cannot parse."""


class ImageError(ValueError):
    """An image, rule or template the checker cannot read."""


@dataclass(frozen=True)
class Template:
    """A parsed path template: segments and an optional verb.

    Each segment is STAR, DSTAR or ("lit", text); variables are expanded.
    """

    segments: tuple
    verb: Optional[str]


def _parse_segments(text: str, template: str, allow_variables: bool) -> list:
    if text == "":
        raise TemplateError(f"empty segment list in {template!r}")
    segments: list = []
    pos = 0
    while True:
        if text.startswith("{", pos):
            if not allow_variables:
                raise TemplateError(f"nested variable in {template!r}")
            end = text.find("}", pos)
            if end < 0:
                raise TemplateError(f"unclosed '{{' in {template!r}")
            body = text[pos + 1 : end]
            if "{" in body:
                raise TemplateError(f"nested variable in {template!r}")
            field, eq, inner = body.partition("=")
            if not FIELD_PATH_RE.fullmatch(field):
                raise TemplateError(f"bad field path {field!r} in {template!r}")
            if eq:
                segments.extend(_parse_segments(inner, template, allow_variables=False))
            else:
                segments.append(STAR)
            pos = end + 1
        else:
            end = text.find("/", pos)
            if end < 0:
                end = len(text)
            segment = text[pos:end]
            if segment == "*":
                segments.append(STAR)
            elif segment == "**":
                segments.append(DSTAR)
            elif LITERAL_RE.fullmatch(segment):
                segments.append(("lit", segment))
            else:
                raise TemplateError(f"bad segment {segment!r} in {template!r}")
            pos = end
        if pos == len(text):
            return segments
        if text[pos] != "/":
            raise TemplateError(f"unexpected {text[pos]!r} in {template!r}")
        pos += 1
        if pos == len(text):
            raise TemplateError(f"trailing '/' in {template!r}")


def parse_template(template: str) -> Template:
    """Parse a google.api.http path template, or raise TemplateError."""
    if not isinstance(template, str) or not template.startswith("/"):
        raise TemplateError(f"template must start with '/': {template!r}")
    body = template[1:]
    # The verb is the ':' suffix outside any variable.
    depth = 0
    colon = -1
    for index, char in enumerate(body):
        if char == "{":
            depth += 1
            if depth > 1:
                raise TemplateError(f"nested variable in {template!r}")
        elif char == "}":
            depth -= 1
            if depth < 0:
                raise TemplateError(f"unbalanced '}}' in {template!r}")
        elif char == ":" and depth == 0:
            colon = index
            break
    verb = None
    if colon >= 0:
        verb = body[colon + 1 :]
        body = body[:colon]
        if not LITERAL_RE.fullmatch(verb):
            raise TemplateError(f"bad verb {verb!r} in {template!r}")
    return Template(tuple(_parse_segments(body, template, allow_variables=True)), verb)


def _intersect(a: tuple, b: tuple) -> Optional[list]:
    """One segment list matched by both patterns, or None.

    A dynamic programme over the two segment lists; DSTAR matches zero or
    more segments on either side.
    """

    @functools.lru_cache(maxsize=None)
    def walk(i: int, j: int) -> Optional[tuple]:
        if i == len(a) and j == len(b):
            return ()
        if i < len(a) and a[i] == DSTAR:
            rest = walk(i + 1, j)  # a's ** matches no more segments
            if rest is not None:
                return rest
            if j < len(b):
                if b[j] == DSTAR:
                    return walk(i, j + 1)
                rest = walk(i, j + 1)  # a's ** takes the segment b[j] matches
                if rest is not None:
                    return (_one(b[j]),) + rest
            return None
        if j < len(b) and b[j] == DSTAR:
            rest = walk(i, j + 1)
            if rest is not None:
                return rest
            if i < len(a):
                rest = walk(i + 1, j)
                if rest is not None:
                    return (_one(a[i]),) + rest
            return None
        if i == len(a) or j == len(b):
            return None
        x, y = a[i], b[j]
        if x[0] == "lit" and y[0] == "lit":
            if x[1] != y[1]:
                return None
            segment = x[1]
        elif x[0] == "lit":
            segment = x[1]
        elif y[0] == "lit":
            segment = y[1]
        else:
            segment = EXAMPLE_SEGMENT
        rest = walk(i + 1, j + 1)
        return None if rest is None else (segment,) + rest

    result = walk(0, 0)
    return None if result is None else list(result)


def _one(segment: tuple) -> str:
    return segment[1] if segment[0] == "lit" else EXAMPLE_SEGMENT


def _colon_forms(segments: tuple) -> list:
    """Verb-less patterns rewritten for URLs whose last segment has a ':'.

    A verb-less template matches the last URL segment as it is, and a literal
    never contains ':', so only a final * (or a ** that reaches the end) can
    match such a segment. Each returned list ends in that STAR.
    """
    if not segments:
        return []
    last = segments[-1]
    if last == STAR:
        return [segments]
    if last == DSTAR:
        head = segments[:-1]
        return [head + (DSTAR, STAR)] + _colon_forms(head)
    return []


def overlap_example(first: str, second: str) -> Optional[str]:
    """A concrete URL both templates match, or None when they cannot clash."""
    a, b = parse_template(first), parse_template(second)
    if a.verb is not None and b.verb is not None:
        if a.verb != b.verb:
            return None
        found = _intersect(a.segments, b.segments)
        verb = a.verb
    elif a.verb is None and b.verb is None:
        found = _intersect(a.segments, b.segments)
        verb = None
    else:
        with_verb, plain = (a, b) if a.verb is not None else (b, a)
        verb = with_verb.verb
        found = None
        for form in _colon_forms(plain.segments):
            found = _intersect(with_verb.segments, form)
            if found is not None:
                break
    if found is None:
        return None
    url = "/" + "/".join(found)
    return url + ":" + verb if verb is not None else url


@dataclass(frozen=True)
class Route:
    rpc: str
    http_method: str
    template: str


@dataclass(frozen=True)
class Clash:
    first: Route
    second: Route
    example: str


def _rule_routes(rpc: str, rule, nested: bool) -> list:
    if not isinstance(rule, dict):
        raise ImageError(f"{rpc}: google.api.http rule is not an object")
    routes = []
    patterns = [key for key in HTTP_METHODS + ("custom",) if key in rule]
    if len(patterns) != 1:
        raise ImageError(f"{rpc}: google.api.http rule needs exactly one pattern")
    key = patterns[0]
    if key == "custom":
        custom = rule["custom"]
        if not isinstance(custom, dict) or not isinstance(custom.get("kind"), str) \
                or not custom["kind"] or "path" not in custom:
            raise ImageError(f"{rpc}: custom rule needs a kind and a path")
        method, path = custom["kind"].upper(), custom["path"]
    else:
        method, path = key.upper(), rule[key]
    try:
        parse_template(path)
    except TemplateError as err:
        raise ImageError(f"{rpc}: {err}") from None
    routes.append(Route(rpc, method, path))
    extra = rule.get("additionalBindings", rule.get("additional_bindings", []))
    if not isinstance(extra, list):
        raise ImageError(f"{rpc}: additional_bindings is not a list")
    if extra and nested:
        raise ImageError(f"{rpc}: nested additional_bindings")
    for binding in extra:
        routes.extend(_rule_routes(rpc, binding, nested=True))
    return routes


def collect_routes(image) -> list:
    """Every google.api.http route in a buf JSON image, in image order."""
    if not isinstance(image, dict) or not isinstance(image.get("file"), list):
        raise ImageError("image has no file list")
    routes = []
    for file in image["file"]:
        if not isinstance(file, dict):
            raise ImageError("image file entry is not an object")
        package = file.get("package", "")
        services = file.get("service", [])
        if not isinstance(services, list):
            raise ImageError(f"{file.get('name', '?')}: service is not a list")
        for service in services:
            if not isinstance(service, dict) or not isinstance(service.get("method", []), list):
                raise ImageError(f"{file.get('name', '?')}: malformed service")
            for method in service.get("method", []):
                if not isinstance(method, dict):
                    raise ImageError(f"{file.get('name', '?')}: malformed method")
                rpc = ".".join(p for p in (package, service.get("name"), method.get("name")) if p)
                options = method.get("options") or {}
                if "[google.api.http]" in options:
                    routes.extend(_rule_routes(rpc, options["[google.api.http]"], nested=False))
    return routes


def find_clashes(routes: list) -> list:
    """Every pair of routes with the same HTTP method that match one URL."""
    clashes = []
    for index, first in enumerate(routes):
        for second in routes[index + 1 :]:
            if first.http_method != second.http_method:
                continue
            example = overlap_example(first.template, second.template)
            if example is not None:
                clashes.append(Clash(first, second, example))
    return clashes


def main(argv=None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("usage: check_http_routes.py <image.json>", file=sys.stderr)
        return 2
    try:
        with open(args[0], encoding="utf-8") as handle:
            image = json.load(handle)
    except (OSError, ValueError) as err:
        print(f"error: cannot read image {args[0]}: {err}", file=sys.stderr)
        return 2
    try:
        routes = collect_routes(image)
    except ImageError as err:
        print(f"error: {err}", file=sys.stderr)
        return 2
    if not routes:
        print("error: image has no google.api.http rules; refusing to pass", file=sys.stderr)
        return 2
    clashes = find_clashes(routes)
    for clash in clashes:
        method = clash.first.http_method
        print(
            f"route clash: {clash.first.rpc} {method} {clash.first.template}"
            f" and {clash.second.rpc} {method} {clash.second.template};"
            f" example {method} {clash.example}"
        )
    print(f"checked {len(routes)} routes, {len(clashes)} clashes")
    return 1 if clashes else 0


if __name__ == "__main__":
    sys.exit(main())
