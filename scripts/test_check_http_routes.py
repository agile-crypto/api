#!/usr/bin/env python3
"""Tests for check_http_routes.py (api#7).

Expected results come from the route-clash semantics in the api#7 plan,
not from the checker's own code: each case states whether the two
templates can match one concrete URL.
"""

import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_http_routes as checker


def rule(method: str, path: str, *extra: dict) -> dict:
    """A google.api.http rule as the buf JSON image writes it."""
    if method.startswith("custom:"):
        value = {"custom": {"kind": method.split(":", 1)[1], "path": path}}
    else:
        value = {method: path}
    value["body"] = "*"
    if extra:
        value["additionalBindings"] = list(extra)
    return value


def image(*methods: tuple) -> dict:
    """A one-file image: each entry is (service, method, rule or None)."""
    services: dict = {}
    for service, name, http in methods:
        method = {"name": name, "inputType": ".t.Req", "outputType": ".t.Resp"}
        if http is not None:
            method["options"] = {"[google.api.http]": http}
        services.setdefault(service, []).append(method)
    return {
        "file": [
            {
                "name": "t.proto",
                "package": "t.v1",
                "service": [{"name": s, "method": m} for s, m in services.items()],
            }
        ]
    }


class TemplateOverlapTest(unittest.TestCase):
    """The matcher: do two path templates match at least one common URL?"""

    def assertClash(self, a: str, b: str) -> None:
        example = checker.overlap_example(a, b)
        self.assertIsNotNone(example, f"{a} and {b} should clash")
        # The example must itself be a URL both templates match.
        self.assertIsNotNone(checker.overlap_example(a, example))
        self.assertIsNotNone(checker.overlap_example(b, example))

    def assertNoClash(self, a: str, b: str) -> None:
        self.assertIsNone(checker.overlap_example(a, b), f"{a} and {b} should not clash")
        self.assertIsNone(checker.overlap_example(b, a), f"{b} and {a} should not clash")

    # Negative cases: must report a clash.

    def test_old_verify_publickey_pair_clashes(self) -> None:
        self.assertEqual(
            "/v1/verify/publickey",
            checker.overlap_example("/v1/verify/{key_name}", "/v1/verify/publickey"),
        )

    def test_literal_against_variable_in_same_position_clashes(self) -> None:
        self.assertClash("/v1/keys/{name}", "/v1/keys/latest")
        self.assertClash("/v1/keys/latest", "/v1/keys/{name}")

    def test_same_path_with_different_variable_names_clashes(self) -> None:
        self.assertClash("/v1/keys/{name}", "/v1/keys/{key_id}")

    def test_double_wildcard_swallows_longer_path(self) -> None:
        self.assertEqual(
            "/v1/files/a/b/c",
            checker.overlap_example("/v1/files/{path=**}", "/v1/files/a/b/c"),
        )

    def test_double_wildcard_matches_zero_segments(self) -> None:
        self.assertClash("/v1/files/{path=**}", "/v1/files")

    def test_double_wildcard_on_both_sides_clashes(self) -> None:
        self.assertClash("/v1/{a=**}/x", "/v1/y/{b=**}")

    def test_verb_against_variable_last_segment_clashes(self) -> None:
        self.assertEqual(
            "/v1/keys:import",
            checker.overlap_example("/v1/keys:import", "/v1/{name}"),
        )

    def test_verb_against_variable_with_same_verb_clashes(self) -> None:
        self.assertClash("/v1/keys:import", "/v1/{name}:import")

    def test_nested_variable_template_clashes(self) -> None:
        self.assertClash("/v1/{name=keys/*}", "/v1/keys/k1")

    def test_wildcard_segment_clashes_with_literal(self) -> None:
        self.assertClash("/v1/*/rotate", "/v1/k1/{x}")

    def test_double_wildcard_with_verb_clashes(self) -> None:
        self.assertClash("/v1/{name=**}:run", "/v1/a/b:run")
        self.assertClash("/v1/{name=**}:run", "/v1:run")

    # Positive cases: must not report a clash.

    def test_different_path_lengths_do_not_clash(self) -> None:
        self.assertNoClash("/v1/keys/{name}", "/v1/keys/{name}/rotate")

    def test_verb_against_plain_literal_path_does_not_clash(self) -> None:
        self.assertNoClash("/v1/keys:import", "/v1/keys")

    def test_fixed_verify_publickey_pair_does_not_clash(self) -> None:
        self.assertNoClash("/v1/verify/{key_name}", "/v1/verify:publickey")

    def test_different_verbs_on_same_path_do_not_clash(self) -> None:
        self.assertNoClash("/v1/keys:import", "/v1/keys:export")
        self.assertNoClash("/v1/{name}:import", "/v1/{name}:export")

    def test_different_literals_do_not_clash(self) -> None:
        self.assertNoClash("/v1/verify/digest/{key_name}", "/v1/verify/init/{key_name}")

    def test_double_wildcard_does_not_match_other_prefix(self) -> None:
        self.assertNoClash("/v1/files/{path=**}", "/v1/keys/a")

    # Fail closed: templates the checker cannot parse are errors.

    def test_malformed_templates_raise(self) -> None:
        for template in [
            "",
            "v1/keys",
            "/",
            "/v1//keys",
            "/v1/keys/",
            "/v1/{name",
            "/v1/{name}}",
            "/v1/{}",
            "/v1/{name=}",
            "/v1/{a={b}}",
            "/v1/keys:",
            "/v1/keys:a:b",
            "/v1/ke*ys",
            "/v1/{na-me}",
        ]:
            with self.subTest(template=template):
                with self.assertRaises(checker.TemplateError):
                    checker.overlap_example(template, "/v1/keys")


class FindClashesTest(unittest.TestCase):
    """Routes read from an image, compared per HTTP method."""

    def clash_pairs(self, img: dict) -> list:
        return [
            (c.first.rpc, c.second.rpc, c.first.http_method)
            for c in checker.find_clashes(checker.collect_routes(img))
        ]

    def test_old_verify_routes_clash_and_name_both_rpcs(self) -> None:
        img = image(
            ("CryptoService", "Verify", rule("post", "/v1/verify/{key_name}")),
            ("CryptoService", "VerifyWithPublicKey", rule("post", "/v1/verify/publickey")),
        )
        self.assertEqual(
            [("t.v1.CryptoService.Verify", "t.v1.CryptoService.VerifyWithPublicKey", "POST")],
            self.clash_pairs(img),
        )

    def test_clash_reached_only_through_additional_bindings(self) -> None:
        img = image(
            ("S", "Get", rule("get", "/v1/keys/{name}")),
            ("S", "Latest", rule("get", "/v1/latest", {"get": "/v1/keys/latest"})),
        )
        self.assertEqual([("t.v1.S.Get", "t.v1.S.Latest", "GET")], self.clash_pairs(img))

    def test_additional_bindings_of_one_rpc_are_compared_with_each_other(self) -> None:
        img = image(("S", "Get", rule("get", "/v1/keys/{name}", {"get": "/v1/keys/{id}"})))
        self.assertEqual([("t.v1.S.Get", "t.v1.S.Get", "GET")], self.clash_pairs(img))

    def test_exact_duplicate_route_on_two_rpcs_clashes(self) -> None:
        img = image(
            ("S", "A", rule("post", "/v1/keys:import")),
            ("T", "B", rule("post", "/v1/keys:import")),
        )
        self.assertEqual([("t.v1.S.A", "t.v1.T.B", "POST")], self.clash_pairs(img))

    def test_custom_methods_with_same_kind_clash(self) -> None:
        img = image(
            ("S", "A", rule("custom:HEAD", "/v1/keys/{name}")),
            ("S", "B", rule("custom:HEAD", "/v1/keys/k1")),
        )
        self.assertEqual([("t.v1.S.A", "t.v1.S.B", "HEAD")], self.clash_pairs(img))

    def test_custom_methods_with_different_kinds_do_not_clash(self) -> None:
        img = image(
            ("S", "A", rule("custom:HEAD", "/v1/keys/{name}")),
            ("S", "B", rule("custom:OPTIONS", "/v1/keys/{name}")),
        )
        self.assertEqual([], self.clash_pairs(img))

    def test_same_path_with_different_methods_does_not_clash(self) -> None:
        img = image(
            ("S", "Get", rule("get", "/v1/keys/{name}")),
            ("S", "Delete", rule("delete", "/v1/keys/{name}")),
        )
        self.assertEqual([], self.clash_pairs(img))

    def test_fixed_verify_routes_do_not_clash(self) -> None:
        img = image(
            ("CryptoService", "Verify", rule("post", "/v1/verify/{key_name}")),
            ("CryptoService", "VerifyWithPublicKey", rule("post", "/v1/verify:publickey")),
        )
        self.assertEqual([], self.clash_pairs(img))

    def test_methods_without_http_rule_are_skipped(self) -> None:
        img = image(
            ("S", "Get", rule("get", "/v1/keys/{name}")),
            ("S", "Internal", None),
        )
        self.assertEqual(1, len(checker.collect_routes(img)))

    def test_rule_without_pattern_is_an_error(self) -> None:
        img = image(("S", "A", {"body": "*"}))
        with self.assertRaises(checker.ImageError):
            checker.collect_routes(img)

    def test_rule_with_unparseable_template_is_an_error(self) -> None:
        img = image(("S", "A", rule("get", "/v1/{name")))
        with self.assertRaises(checker.ImageError):
            checker.collect_routes(img)

    def test_image_without_files_is_an_error(self) -> None:
        for img in [{}, {"file": "x"}, [], {"file": [{"service": "x"}]}]:
            with self.subTest(img=img):
                with self.assertRaises(checker.ImageError):
                    checker.collect_routes(img)


class MainTest(unittest.TestCase):
    """End to end through main(): exit codes and output."""

    def run_main(self, content) -> tuple:
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "image.json")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(content if isinstance(content, str) else json.dumps(content))
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = checker.main([path])
        return code, out.getvalue(), err.getvalue()

    def test_clash_exits_1_and_names_both_rpcs_and_example(self) -> None:
        code, out, _ = self.run_main(
            image(
                ("CryptoService", "Verify", rule("post", "/v1/verify/{key_name}")),
                ("CryptoService", "VerifyWithPublicKey", rule("post", "/v1/verify/publickey")),
            )
        )
        self.assertEqual(1, code)
        self.assertIn("t.v1.CryptoService.Verify ", out)
        self.assertIn("t.v1.CryptoService.VerifyWithPublicKey", out)
        self.assertIn("/v1/verify/{key_name}", out)
        self.assertIn("example POST /v1/verify/publickey", out)
        self.assertIn("checked 2 routes, 1 clashes", out)

    def test_no_clash_exits_0_and_prints_only_the_count(self) -> None:
        code, out, err = self.run_main(
            image(
                ("CryptoService", "Verify", rule("post", "/v1/verify/{key_name}")),
                ("CryptoService", "VerifyWithPublicKey", rule("post", "/v1/verify:publickey")),
            )
        )
        self.assertEqual((0, "checked 2 routes, 0 clashes\n", ""), (code, out, err))

    def test_image_without_http_rules_exits_2(self) -> None:
        code, _, err = self.run_main(image(("S", "A", None)))
        self.assertEqual(2, code)
        self.assertIn("no google.api.http rules", err)

    def test_malformed_template_exits_2(self) -> None:
        code, _, err = self.run_main(image(("S", "A", rule("get", "/v1/{name"))))
        self.assertEqual(2, code)
        self.assertIn("t.v1.S.A", err)

    def test_unreadable_image_exits_2(self) -> None:
        self.assertEqual(2, self.run_main("not json")[0])
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(2, checker.main(["/nonexistent/image.json"]))

    def test_usage_error_exits_2(self) -> None:
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(2, checker.main([]))
            self.assertEqual(2, checker.main(["a", "b"]))


if __name__ == "__main__":
    unittest.main()
