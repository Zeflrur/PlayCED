#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Canonical JSON, the same bytes as the engine's `canonicalJson` (RFC 8785 style), in Python.

Rules, pinned by tests/fixtures/canonical_vectors.json:
- keys sorted by UTF-16 code unit (not by code point), no spaces;
- strings escaped like JSON.stringify: quote, backslash, \\b \\f \\n \\r \\t, other control characters as \\u00xx;
- numbers as ECMAScript prints them (shortest round-trip digits, exponent form from 1e21 and below 1e-6);
- -0 is 0; NaN and Infinity are refused; an integer is read as a double, as JavaScript would read it;
- a lone surrogate in a string is refused.
"""
import hashlib
import json
import math
import sys
from decimal import Decimal


class CanonicalError(ValueError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def es_number(value):
    """The text JavaScript's String(number) gives for this value."""
    if isinstance(value, int):
        try:
            value = float(value)
        except OverflowError:
            raise CanonicalError("NON_FINITE", "integer too large for a double") from None
    if not math.isfinite(value):
        raise CanonicalError("NON_FINITE", "NaN and Infinity are forbidden")
    if value == 0:
        return "0"
    sign = "-" if value < 0 else ""
    _, digit_tuple, exponent = Decimal(repr(abs(value))).as_tuple()
    digits = "".join(str(d) for d in digit_tuple)
    while len(digits) > 1 and digits.endswith("0"):
        digits, exponent = digits[:-1], exponent + 1
    k, n = len(digits), exponent + len(digits)       # value = 0.DIGITS x 10^n
    if k <= n <= 21:
        body = digits + "0" * (n - k)
    elif 0 < n <= 21:
        body = digits[:n] + "." + digits[n:]
    elif -6 < n <= 0:
        body = "0." + "0" * (-n) + digits
    else:
        e = n - 1
        body = digits[0] + ("." + digits[1:] if k > 1 else "") + "e" + ("+" if e >= 0 else "-") + str(abs(e))
    return sign + body


_SHORT = {'"': '\\"', "\\": "\\\\", "\b": "\\b", "\f": "\\f", "\n": "\\n", "\r": "\\r", "\t": "\\t"}


def json_string(text):
    if any(0xD800 <= ord(c) <= 0xDFFF for c in text):
        raise CanonicalError("BAD_STRING", "canonical JSON forbids lone surrogates")
    out = []
    for c in text:
        if c in _SHORT:
            out.append(_SHORT[c])
        elif ord(c) < 0x20:
            out.append("\\u%04x" % ord(c))
        else:
            out.append(c)
    return '"' + "".join(out) + '"'


def canonical_json(value):
    if value is None:
        return "null"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, (int, float)):
        return es_number(value)
    if isinstance(value, str):
        return json_string(value)
    if isinstance(value, (list, tuple)):
        return "[" + ",".join(canonical_json(v) for v in value) + "]"
    if isinstance(value, dict):
        for key in value:
            json_string(key)                                   # refuse bad keys before sorting
        keys = sorted(value, key=lambda k: k.encode("utf-16-be"))   # UTF-16 code unit order
        return "{" + ",".join(json_string(k) + ":" + canonical_json(value[k]) for k in keys) + "}"
    raise CanonicalError("BAD_SCHEMA", "unsupported type: " + type(value).__name__)


def sha256_canonical(value):
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


if __name__ == "__main__":
    print(canonical_json(json.loads(sys.stdin.read())))
