"""Offline configuration and launch-contract tests. No model subprocesses."""

from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("bundle", ROOT / "scripts/bundle.py")
bundle = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(bundle)


def public_markdown():
    for root in ("docs", "skills/agent-orch-router", "skills/claude-delegation"):
        yield from (ROOT / root).rglob("*.md")
    yield ROOT / "README.md"


class RoutingTests(unittest.TestCase):
    def setUp(self):
        self.config = bundle.load_config()

    def resolve(self, **kwargs):
        return bundle.resolve(self.config, **kwargs)

    def test_default_config_and_standard_catalog(self):
        self.assertEqual(self.config["controller_design"], "codex-first")
        self.assertTrue(self.config["claude"]["modes"]["orchestration"]["enabled"])
        self.assertEqual(bundle.profile(self.config, "CSX")["effort"], "xhigh")
        self.assertEqual(bundle.profile(self.config, "CSX")["model"], "claude-sonnet-5-6")
        self.assertTrue(all(item["service_tier"] == "standard" for item in self.config["profiles"].values()
                            if item["provider"] == "codex"))
        self.assertEqual(self.resolve()["routing_variant"], "codex-primary")
        self.assertEqual([e["code"] for e in self.resolve()["choices"]], ["SH", "OM", "GNH"])

    def test_execution_style_default_and_overrides(self):
        self.assertEqual(self.resolve()["execution_style"], "adaptive")
        for style in ("supporting", "pure-orchestration"):
            config = bundle.merge(self.config, {"execution_style": style})
            bundle.validate(config)
            self.assertEqual(bundle.resolve(config)["execution_style"], style)

    def test_designs_invert_native_and_external_routes(self):
        for design, codex, claude in [("codex-first", "native-codex", "external-claude"),
                                       ("claude-first", "external-codex", "native-claude")]:
            self.assertEqual(self.resolve(code="AM", design=design)["choices"][0]["dispatch"], codex)
            self.assertEqual(self.resolve(code="OH", role="qa", design=design)["choices"][0]["dispatch"], claude)

    def test_optional_concurrency_limits_preserve_explicit_overlays(self):
        for design in self.config["designs"]:
            result = self.resolve(design=design)
            self.assertEqual(result["limits"], {key: None for key in bundle.LIMIT_KEYS})
        for key in bundle.LIMIT_KEYS:
            for value in (None, 1, 2, 12):
                config = bundle.merge(self.config, {key: value})
                bundle.validate(config)
                self.assertEqual(bundle.resolve(config)["limits"][key], value)
            config = deepcopy(self.config)
            del config[key]
            bundle.validate(config)
            self.assertIsNone(bundle.resolve(config)["limits"][key])
            for value in (0, -1, True, False, 1.5, "3", []):
                with self.subTest(key=key, value=value), self.assertRaisesRegex(ValueError, key):
                    bundle.validate(bundle.merge(self.config, {key: value}))
        with tempfile.TemporaryDirectory() as directory:
            overlay = Path(directory) / "limits.json"
            overlay.write_text(json.dumps({"max_parallel_workers": 7, "max_external_sessions_per_assignment": 4}))
            config = bundle.load_config(presets=["opus-haiku"], overlays=[overlay])
            self.assertEqual(bundle.resolve(config)["limits"],
                             {"max_parallel_workers": 7, "max_external_sessions_per_assignment": 4})

    def test_role_boundary_is_not_waived_by_model_code(self):
        with self.assertRaisesRegex(ValueError, "role/lifecycle"):
            self.resolve(mode="ui-pro", code="SH", role="implementation")
        allowed = self.resolve(mode="ui-pro", code="SH", role="implementation", role_override=True)
        self.assertTrue(allowed["overrides"]["role_or_lifecycle"])

    def test_explicit_permission_role_is_independent_of_review_routing(self):
        result = self.resolve(code="OH", role="qa", claude_mode="implementation")
        self.assertEqual(result["choices"][0]["claude_mode"], "implementation")
        self.assertEqual(result["role"], "qa")

    def test_one_off_restriction(self):
        with self.assertRaisesRegex(ValueError, "role/lifecycle"):
            self.resolve(mode="performance", code="FH", assignment_kind="controller")

    def test_ongoing_thread_and_final_review_are_separate(self):
        self.config["modes"]["restricted-review"] = [{"profile": "OX", "roles": ["qa", "spec-review"],
                                                     "ongoing_thread_only": True, "final_only": True}]
        for kwargs in ({}, {"ongoing": True}, {"final": True}):
            with self.assertRaisesRegex(ValueError, "role/lifecycle"):
                self.resolve(mode="restricted-review", code="OX", role="qa", **kwargs)
        result = self.resolve(mode="restricted-review", code="OX", role="qa", ongoing=True, final=True)
        self.assertEqual(result["choices"][0]["claude_mode"], "implementation")

    def test_author_and_browser_operator_use_separate_jobs(self):
        for mode, author, browser in [("efficient", "SM", "TM"), ("balanced", "SH", "AL"),
                                      ("performance", "OH", "AM")]:
            self.assertEqual(self.resolve(mode=mode)["choices"][0]["code"], author)
            self.assertEqual(self.resolve(mode=mode, role="browser")["choices"][0]["code"], browser)
        self.assertEqual(self.resolve(mode="efficient", code="AL", role="browser")["choices"][0]["code"], "AL")

    def test_burn_modes_are_provider_exclusive_under_both_designs(self):
        for mode, provider, expected in [("codex-burn", "codex", ["SM", "SH", "SX", "AH", "AX", "AMAX"]),
                                          ("claude-burn", "claude", ["HMAX", "CSH", "OM", "OH", "OX", "OMAX"]),
                                          ("gemini-burn", "gemini", ["GHM", "GNM", "GNH", "GNX"])]:
            self.assertEqual([entry["profile"] for entry in bundle.mode_pools(self.config)[mode]], expected)
            for design in ("codex-first", "claude-first"):
                for role in self.config["roles"]:
                    if mode == "gemini-burn" and role in {"frontend", "integration", "browser"}:
                        continue
                    result = self.resolve(mode=mode, design=design, role=role, burn_account="work-account", burn_endpoint="reset")
                    self.assertTrue(all(choice["provider"] == provider for choice in result["choices"]))
                    dispatch = ("native-" if design == provider + "-first" else "external-") + provider
                    self.assertTrue(all(choice["dispatch"] == dispatch for choice in result["choices"]))
                    self.assertEqual(result["burn"], {"provider": provider, "account": "work-account", "endpoint": "reset"})
            other = "OH" if provider == "codex" else "SM"
            with self.assertRaisesRegex(ValueError, "outside"):
                self.resolve(mode=mode, code=other, role="qa", burn_account="work-account", burn_endpoint="reset")
            exception = self.resolve(mode=mode, code=other, role="qa", allow_out_of_pool=True, role_override=True,
                                     burn_account="work-account", burn_endpoint="reset")
            self.assertTrue(exception["burn"]["out_of_provider_exception"])
            self.assertIn("does not apply", exception["notice"])
            self.assertTrue(exception["overrides"]["out_of_pool"])
            with self.assertRaisesRegex(ValueError, "profiles only"):
                bundle.validate(bundle.merge(self.config, {"modes": {mode: [{"profile": other}]}}))

    def test_burn_modes_require_explicit_invocation_account_and_endpoint(self):
        for mode in bundle.BURN_PROVIDERS:
            for kwargs in ({}, {"burn_account": "account"}, {"burn_endpoint": "reset"},
                           {"burn_account": " ", "burn_endpoint": "reset"}):
                with self.assertRaisesRegex(ValueError, "identified"):
                    self.resolve(mode=mode, **kwargs)
            self.config["default_mode"] = mode
            with self.assertRaisesRegex(ValueError, "explicit invocation"):
                self.resolve(burn_account="account", burn_endpoint="reset")
        with self.assertRaisesRegex(ValueError, "only to burn"):
            self.resolve(mode="balanced", burn_account="account", burn_endpoint="reset")

    def test_claude_burn_native_haiku_and_role_limits_remain_independent(self):
        kwargs = {"mode": "claude-burn", "burn_account": "claude-work", "burn_endpoint": "queue end"}
        haiku = self.resolve(code="HMAX", design="claude-first", **kwargs)["choices"][0]
        self.assertEqual(haiku["dispatch"], "native-claude")
        self.assertEqual(haiku["model"], "claude-haiku-5-5")
        self.assertEqual(haiku["claude_mode"], "implementation")
        for code, extra in [("HMAX", {"assignment_kind": "controller"})]:
            with self.assertRaisesRegex(ValueError, "role/lifecycle"):
                self.resolve(code=code, **kwargs, **extra)
        for code in ("OM", "OH", "OX", "OMAX"):
            self.assertEqual(self.resolve(code=code, **kwargs)["choices"][0]["claude_mode"], "implementation")
        result = self.resolve(code="CSH", role="qa", claude_mode="implementation", **kwargs)
        self.assertEqual(result["choices"][0]["claude_mode"], "implementation")
        self.assertEqual(result["role"], "qa")

    def test_retired_modes_and_codes_fail_without_fallback(self):
        for mode in ("fast", "tokenburn", "amusing", "hiq", "balanced-split", "bulk"):
            with self.assertRaisesRegex(ValueError, "retired.*explicitly"):
                self.resolve(mode=mode)
            with self.assertRaisesRegex(ValueError, "retired"):
                bundle.validate(bundle.merge(self.config, {"modes": {mode: [{"profile": "SM"}]}}))
        for code in bundle.RETIRED_PROFILES:
            self.assertNotIn(code, self.config["profiles"])
            with self.assertRaisesRegex(ValueError, "retired.*explicitly"):
                self.resolve(code=code, allow_out_of_pool=True, role_override=True)
            with self.assertRaisesRegex(ValueError, "retired"):
                bundle.validate(bundle.merge(self.config, {"profiles": {code: {"alias_of": "SM"}}}))
        with self.assertRaisesRegex(ValueError, "Standard"):
            bundle.validate(bundle.merge(self.config, {"profiles": {"SM": {"service_tier": "fast"}}}))
        with self.assertRaisesRegex(ValueError, "CSX retains Sonnet XHigh"):
            bundle.validate(bundle.merge(self.config, {"profiles": {"CSX": {"effort": "max"}}}))

    def test_out_of_pool_requires_separate_pool_and_eligibility_overrides(self):
        for mode, code, role in [("balanced", "LMAX", "implementation"), ("codex-burn", "OH", "qa"),
                                 ("codex-burn", "OX", "implementation"), ("claude-burn", "AM", "implementation")]:
            with self.subTest(mode=mode, code=code, role=role):
                kwargs = {"mode": mode, "code": code, "role": role}
                if mode in bundle.BURN_PROVIDERS:
                    kwargs.update(burn_account="work-account", burn_endpoint="queue end")
                for overrides in ({}, {"role_override": True}):
                    with self.assertRaisesRegex(ValueError, "outside"):
                        self.resolve(**kwargs, **overrides)
                with self.assertRaisesRegex(ValueError, "no role/lifecycle eligibility.*--role-override"):
                    self.resolve(**kwargs, allow_out_of_pool=True)
                result = self.resolve(**kwargs, allow_out_of_pool=True, role_override=True)
                self.assertEqual(result["choices"][0]["code"], code)
                self.assertEqual(result["overrides"], {"out_of_pool": True, "role_or_lifecycle": True})

    def test_pool_override_does_not_waive_in_pool_role_or_lifecycle_fences(self):
        for kwargs in ({"code": "SH", "mode": "ui-pro", "role": "implementation"},
                       {"code": "FH", "mode": "performance", "assignment_kind": "controller"}):
            with self.subTest(**kwargs):
                with self.assertRaisesRegex(ValueError, "role/lifecycle restrictions"):
                    self.resolve(**kwargs, allow_out_of_pool=True)
        allowed = self.resolve(code="OH", role="qa", allow_out_of_pool=True)
        self.assertFalse(allowed["overrides"]["role_or_lifecycle"])

    def test_invalid_mode_profile_role_and_alias_cycle(self):
        for kwargs in ({"mode": "missing"}, {"code": "missing"}, {"role": "missing"}):
            with self.assertRaises(ValueError):
                self.resolve(**kwargs)
        self.config["profiles"]["SM"] = {"alias_of": "SH"}
        self.config["profiles"]["SH"] = {"alias_of": "SM"}
        with self.assertRaisesRegex(ValueError, "cycle"):
            bundle.validate(self.config)

    def test_merge_replaces_arrays_and_preserves_other_settings(self):
        result = bundle.merge(self.config, {"modes": {"custom": [{"profile": "SM"}]},
                                           "claude": {"modes": {"implementation": {"timeout_seconds": 42}}}})
        bundle.validate(result)
        self.assertEqual(len(result["modes"]["custom"]), 1)
        self.assertEqual(result["claude"]["modes"]["implementation"]["timeout_seconds"], 42)
        self.assertIsNone(result["claude"]["modes"]["orchestration"]["timeout_seconds"])

    def test_permission_choices_are_configurable_not_role_locked(self):
        for patch in ({"consultation": {"tools": ["Read", "Bash"]}},
                      {"consultation": {"permission_mode": "auto"}},
                      {"implementation": {"permission_mode": "bypassPermissions"}}):
            bundle.validate(bundle.merge(self.config, {"claude": {"modes": patch}}))

    def test_validation_rejects_technical_conflicts_and_invalid_permissions(self):
        for patch in ({"consultation": {"restricted": True, "permission_mode": "bypassPermissions"}},
                      {"implementation": {"permission_mode": "invalid-mode"}},
                      {"implementation": {"tools": {"not": "a tool list"}}}):
            with self.assertRaises(ValueError):
                bundle.validate(bundle.merge(self.config, {"claude": {"modes": patch}}))

    def test_invalid_deadlines_and_concurrency(self):
        for value in (0, -1, True, "3600"):
            for field in ("timeout_seconds", "idle_timeout_seconds"):
                with self.assertRaises(ValueError):
                    bundle.validate(bundle.merge(self.config, {"claude": {"modes": {"implementation": {field: value}}}}))
        with self.assertRaises(ValueError):
            bundle.validate(bundle.merge(self.config, {"max_parallel_workers": 0}))

    def test_disabling_preset_with_later_local_policy(self):
        self.config = bundle.load_config(presets=["opus-haiku"])
        self.config["claude"]["modes"]["orchestration"]["enabled"] = False
        with self.assertRaisesRegex(ValueError, "disabled"):
            self.resolve(mode="opus-haiku", code="OH", claude_mode="orchestration")

    def test_role_override_prefers_an_eligible_entry(self):
        plain = self.resolve(code="AH", role="implementation")["choices"][0]
        self.assertTrue(plain["explicit_only"])
        self.assertEqual(self.resolve(code="AH", role="implementation", role_override=True)["choices"][0], plain)

    def test_disabled_profile_is_disabled_under_its_aliases(self):
        config = bundle.merge(self.config, {"profiles": {"OPUS": {"alias_of": "OM"}}, "disabled_profiles": ["OM"]})
        for code in ("OM", "OPUS"):
            with self.assertRaisesRegex(ValueError, "Disabled profile"):
                bundle.resolve(config, mode="balanced", job="Builder", code=code)
        config["disabled_profiles"] = ["OPUS"]
        self.assertEqual(bundle.resolve(config, mode="balanced", job="Builder", code="OM")["choices"][0]["code"], "OM")

    def test_sandbox_roles_must_exist(self):
        for key in ("Reviewer", "review"):
            with self.assertRaisesRegex(ValueError, "sandbox_by_role"):
                bundle.validate(bundle.merge(self.config, {"codex": {"sandbox_by_role": {key: "read-only"}}}))

    def test_no_silent_orchestration_or_model_substitution(self):
        with self.assertRaisesRegex(ValueError, "role/lifecycle"):
            self.resolve(code="OH", role="frontend", claude_mode="orchestration")
        with self.assertRaisesRegex(ValueError, "role/lifecycle"):
            self.resolve(code="OH", role="frontend")
        result = self.resolve(code="OM", role="frontend")
        self.assertEqual(result["choices"][0]["model"], "claude-opus-5-6")
        self.assertEqual(result["choices"][0]["claude_mode"], "implementation")


class VariantTests(unittest.TestCase):
    def setUp(self):
        self.config = bundle.load_config()

    def test_exact_bundled_pools_and_counts(self):
        expected = {
            "fleet": "GHM GNM GNH GNX SM SH SX OM OH OX AL AX FH",
            "swarm": "GNX SH OH",
            "browser-3d": "GNH AH SM SX AL OH OX AX AMAX OM FH GNX",
            "complex-3d": "GNH AH SH SX OH OX AX AMAX FH GNX",
            "council": "SMAX OX GNX",
            "council-fast": "SX OM GNH",
            "council-max": "SMAX OX GNX FH AX MFX",
            "frontier-research": "AMAX GNX OX FH SX GNH",
            "codex-burn": "SM SH SX AH AX AMAX",
            "claude-burn": "HMAX CSH OM OH OX OMAX",
            "gemini-burn": "GHM GNM GNH GNX",
        }
        pools = bundle.mode_pools(self.config)
        for mode, count in {"efficient": 7, "balanced": 9, "performance": 9, "ui-pro": 6}.items():
            self.assertEqual(len(self.config["role_modes"][mode]), count)
            self.assertEqual(len(pools.pop(mode)), count * 3 + len(self.config["role_exceptions"].get(mode, [])))
        self.assertEqual({mode: [e["profile"] for e in pool] for mode, pool in pools.items()},
                         {mode: codes.split() for mode, codes in expected.items()})
        self.assertEqual(list(self.config["variants"]), ["codex-primary"])
        self.assertEqual(self.config["variants"]["codex-primary"]["modes"], {})

    def test_3d_primary_and_on_call_neon_authoring_across_hosts(self):
        no_neon = bundle.merge(self.config, {"adapters": {"gemini:antigravity_subscription": {"verified": False}}})
        for mode, opus in (("browser-3d", "OM"), ("complex-3d", "OH")):
            for design in self.config["designs"]:
                with self.subTest(mode=mode, design=design):
                    kwargs = dict(mode=mode, design=design)
                    self.assertEqual(bundle.resolve(self.config, code=opus, **kwargs)["choices"][0]["code"], opus)
                    authoring = bundle.resolve(self.config, role="implementation", **kwargs)
                    gnh = authoring["choices"][0]
                    self.assertEqual((gnh["code"], gnh["slot"], gnh["dispatch"]),
                                     ("GNH", "scene-author", "external-gemini"))
                    self.assertFalse(gnh["execution"]["account_access_verified"])
                    self.assertNotIn("GNX", {c["code"] for c in authoring["choices"]})
                    unavailable = bundle.resolve(no_neon, **kwargs)
                    self.assertIn("GNH", unavailable["unavailable_profiles"])
                    self.assertNotIn("GNH", {c["code"] for c in unavailable["choices"]})
                    review = bundle.resolve(self.config, role="qa", **kwargs)
                    self.assertEqual(review["choices"][0]["code"], "AH")
                    eligible_review = {c["code"] for c in review["choices"]}
                    self.assertTrue({"GNH", "GNX"}.isdisjoint(eligible_review))
                    self.assertTrue({"AH", "AX"}.issubset(eligible_review))
                    self.assertNotIn("AMAX", eligible_review)
                    spatial, = bundle.resolve(self.config, role="qa", code="AMAX", **kwargs)["choices"]
                    self.assertTrue(spatial["explicit_only"])
                    for role, selector in (("research", {"code": "GNX"}),
                                           ("implementation", {"slot": "scene-escalation"})):
                        gnx = bundle.resolve(self.config, role=role, **kwargs, **selector)["choices"][0]
                        self.assertEqual((gnx["code"], gnx["dispatch"], gnx["effort"]),
                                         ("GNX", "external-gemini", "xhigh"))
                        self.assertTrue(gnx["explicit_only"])
                        self.assertTrue(gnx["escalation"])
                        self.assertTrue(gnx["execution"]["adapter_required"])
                        self.assertFalse(gnx["execution"]["account_access_verified"])
                    with self.assertRaisesRegex(ValueError, "role/lifecycle"):
                        bundle.resolve(self.config, code="GNH", role="qa", **kwargs)
        browser = bundle.resolve(self.config, mode="browser-3d", role="browser")
        self.assertEqual([choice["code"] for choice in browser["choices"]], ["AL"])

    def test_swarm_inspects_fixed_seats_without_routing_native_pairs(self):
        coordinator = bundle.resolve(self.config, mode="swarm", role="planning")
        self.assertEqual([entry["code"] for entry in coordinator["choices"]], ["GNX"])
        gnx = coordinator["choices"][0]
        self.assertEqual((gnx["cli_model_id"], gnx["effort"]), ("gemini-4-neon-xhigh", "xhigh"))
        self.assertFalse(gnx["execution"]["launch_plan_supported"])
        with self.assertRaisesRegex(ValueError, "No bundled launch adapter"):
            bundle.launch_plan(coordinator, ROOT, __file__, ROOT / ".runs/test")
        for role in ("implementation", "qa", "spec-review"):
            with self.subTest(role=role), self.assertRaisesRegex(ValueError, "No eligible profile"):
                bundle.resolve(self.config, mode="swarm", role=role)
        for seat in ("SH", "OH"):
            with self.subTest(seat=seat):
                reviewer = bundle.resolve(self.config, mode="swarm", code=seat, role="qa")["choices"][0]
                self.assertTrue(reviewer["independent_review"])
                self.assertTrue(reviewer["explicit_only"])
                with self.assertRaisesRegex(ValueError, "role/lifecycle"):
                    bundle.resolve(self.config, mode="swarm", code=seat, role="implementation")
        for worker in ("GNM", "GNH"):
            with self.subTest(worker=worker), self.assertRaisesRegex(ValueError, "outside the active pool"):
                bundle.resolve(self.config, mode="swarm", code=worker)

    def test_exact_catalog_ids_efforts_and_retained_meanings(self):
        families = {
            "gpt-6-luna": {"LM": "medium", "LMAX": "max"},
            "gpt-6.1-terra": {"TL": "low", "TM": "medium", "TH": "high", "TX": "xhigh"},
            "gpt-6.2-sol": {"SL": "low", "SM": "medium", "SH": "high", "SX": "xhigh", "SMAX": "max"},
            "gpt-6.3-astra": {"AL": "low", "AM": "medium", "AH": "high", "AX": "xhigh", "AMAX": "max"},
            "claude-haiku-5-5": {"HMED": "medium", "HH": "high", "HM": "xhigh", "HMAX": "max"},
            "claude-sonnet-5-6": {"CSM": "medium", "CSH": "high", "CSX": "xhigh", "CSMAX": "max"},
            "claude-opus-5-6": {"OM": "medium", "OH": "high", "OX": "xhigh", "OMAX": "max"},
            "claude-fable-5-2": {"FH": "high", "FX": "xhigh"},
            "muse-wonder-full-1.0": {"MFH": "high", "MFX": "xhigh"}}
        self.assertLessEqual({code for efforts in families.values() for code in efforts}, set(self.config["profiles"]))
        for model, efforts in families.items():
            for code, effort in efforts.items():
                item = bundle.profile(self.config, code)
                self.assertEqual((item["model"], item["effort"]), (model, effort))
                expected_provider = "codex" if model.startswith("gpt-") else "muse" if model.startswith("muse-") else "claude"
                self.assertEqual(item["provider"], expected_provider)
                self.assertTrue(item["description"].strip())
        for code in ("L", "HK", "CNH", "SNX", "SNMAX"):
            with self.assertRaisesRegex(ValueError, "retired"):
                bundle.profile(self.config, code)
        self.assertIsNone(bundle.profile(self.config, "HM")["context_target_tokens"])

    def test_variants_all_modes_roles_and_designs_have_eligible_workers(self):
        for variant in self.config["variants"]:
            for mode in bundle.mode_pools(self.config, variant):
                for role in self.config["roles"]:
                    for design in self.config["designs"]:
                        kwargs = {"burn_account": "work", "burn_endpoint": "queue end"} if mode in bundle.BURN_PROVIDERS else {}
                        excluded_roles = {"council": {"implementation", "frontend", "integration", "browser"},
                                          "council-fast": {"implementation", "frontend", "integration", "browser"},
                                          "council-max": {"implementation", "frontend", "integration", "browser"},
                                          "frontier-research": {"frontend", "browser"}, "gemini-burn": {"frontend", "integration", "browser"},
                                          "fleet": {"frontend"}, "ui-pro": {"research"},
                                          "swarm": set(self.config["roles"]) - {"planning"}}
                        if role in excluded_roles.get(mode, set()):
                            with self.assertRaisesRegex(ValueError, "No eligible profile"):
                                bundle.resolve(self.config, variant=variant, mode=mode, role=role, design=design, **kwargs)
                            continue
                        result = bundle.resolve(self.config, variant=variant, mode=mode, role=role, design=design, **kwargs)
                        self.assertTrue(result["choices"])
                        self.assertEqual(result["routing_variant"], variant)
                        plugin = self.config["designs"][design].get("plugin_agents")
                        for item in result["choices"]:
                            via_plugin = bool(plugin) and item["provider"] in {"codex", "claude"}
                            native = via_plugin or item["provider"] == result["controller"]
                            self.assertEqual(item["dispatch"], ("native-" if native else "external-") + item["provider"])
                            self.assertEqual(item.get("agent"), f"{plugin}:{item['provider']}-{item['code'].lower()}" if via_plugin else None)
                            if mode in bundle.BURN_PROVIDERS:
                                self.assertEqual(item["provider"], bundle.BURN_PROVIDERS[mode])

    def test_variant_does_not_change_controller_permissions_or_effort(self):
        for variant in self.config["variants"]:
            for bias in ("low", "default", "high"):
                result = bundle.resolve(self.config, variant=variant, bias=bias)
                self.assertEqual(result["controller_design"], "codex-first")
                self.assertEqual(result["selection_bias"], bias)
                for item in result["choices"]:
                    self.assertEqual(item["effort"], bundle.profile(self.config, item["code"])["effort"])
                if bias == "low":
                    baseline = [(item["code"], item["effort"]) for item in result["choices"]]
                self.assertEqual([(item["code"], item["effort"]) for item in result["choices"]], baseline)
        native = bundle.resolve(self.config, design="claude-first", code="OM")
        self.assertEqual(native["choices"][0]["dispatch"], "native-claude")
        self.assertEqual(native["choices"][0]["execution"], self.config["claude"]["modes"]["implementation"])

    def test_general_opus_implementation_and_optional_review(self):
        for mode, codes in [("balanced", ["OM"]), ("performance", ["OH", "OX"])]:
            for code in codes:
                result = bundle.resolve(self.config, mode=mode, code=code)
                self.assertEqual(result["choices"][0]["claude_mode"], "implementation")
                self.assertFalse(result["overrides"]["role_or_lifecycle"])
        self.assertNotIn("independent_review", bundle.resolve(self.config, code="SX", role="qa")["choices"][0])
        self.assertTrue(self.config["modes"]["fleet"][-1]["one_off_only"])

    def test_custom_variant_overlays_legacy_modes_and_presets(self):
        config = bundle.merge(self.config, {"variants": {"custom": {"modes": {"local-work": [{"profile": "OM"}]}}}})
        bundle.validate(config)
        self.assertEqual([item["code"] for item in bundle.resolve(config, variant="custom", mode="local-work")["choices"]], ["OM"])
        with self.assertRaisesRegex(ValueError, "Conflicting job"):
            bundle.validate(bundle.merge(config, {"modes": {"balanced": [{"profile": "SH"}]}}))
        config = bundle.merge(config, {"role_modes": {"balanced": {"Builder": ["SM", "GNH", "OM"]}}})
        bundle.validate(config)
        for variant in config["variants"]:
            self.assertEqual(bundle.resolve(config, variant=variant)["choices"][0]["code"], "SM")
        legacy = deepcopy(config)
        del legacy["variants"], legacy["default_variant"]
        bundle.validate(legacy)
        self.assertIsNone(bundle.resolve(legacy)["routing_variant"])
        for variant in self.config["variants"]:
            config = bundle.load_config(presets=["opus-haiku"])
            bundle.validate(config)
            result = bundle.resolve(config, variant=variant, mode="opus-haiku", code="OH", claude_mode="orchestration")
            self.assertIsNone(result["choices"][0]["execution"]["timeout_seconds"])
        with self.assertRaisesRegex(ValueError, "Unknown routing variant"):
            bundle.resolve(self.config, variant="missing")
        with self.assertRaisesRegex(ValueError, "shared top-level"):
            bundle.validate(bundle.merge(self.config, {"variants": {"codex-primary": {"modes": {"codex-burn": [{"profile": "SH"}]}}}}))

    def test_performance_fable_architect_and_fleet_authority(self):
        for design in self.config["designs"]:
            choice = bundle.resolve(self.config, mode="performance", job="Architect", code="FH", design=design)
            self.assertEqual(choice["role"], "planning")
            with self.assertRaisesRegex(ValueError, "role/lifecycle"):
                bundle.resolve(self.config, mode="performance", code="FH", role="implementation", design=design)
            self.assertEqual(bundle.resolve(self.config, mode="fleet", code="FH", design=design)["choices"][0]["code"], "FH")
            with self.assertRaisesRegex(ValueError, "role/lifecycle"):
                bundle.resolve(self.config, mode="fleet", code="FH", design=design, assignment_kind="controller")

    def test_removed_au_fails_without_substitution(self):
        self.assertNotIn("AU", self.config["profiles"])
        with self.assertRaisesRegex(ValueError, "Unknown profile: AU"):
            bundle.profile(self.config, "AU")
        with self.assertRaisesRegex(ValueError, "Unknown profile: AU"):
            bundle.resolve(self.config, code="AU", allow_out_of_pool=True, role_override=True)
        with self.assertRaisesRegex(ValueError, "Profile AUF is retired") as caught:
            bundle.resolve(self.config, code="AUF", allow_out_of_pool=True, role_override=True)
        self.assertIn("Select a verified current Astra profile explicitly", str(caught.exception))
        self.assertNotIn("Select AU", str(caught.exception))
        # A catalog removal does not ban generic dispatcher effort controls.
        self.assertIn("ultra", bundle.EFFORTS)

    def test_fable_specialists_and_retired_efforts(self):
        for code in ("FM", "FMAX"):
            with self.assertRaisesRegex(ValueError, "Unknown profile"):
                bundle.resolve(self.config, mode="fleet", code=code, allow_out_of_pool=True, role_override=True)
            self.assertFalse((ROOT / "plugins/agent-orch/agents" / f"claude-{code.lower()}.md").exists())
        for code in ("FH", "FX"):
            self.assertIn(code, self.config["catalogs"]["specialists"])
        for mode in ("fleet", "browser-3d", "complex-3d"):
            for role in ("planning", "implementation"):
                automatic = bundle.resolve(self.config, mode=mode, role=role)
                self.assertNotIn("FH", [c["code"] for c in automatic["choices"]])
                pinned = bundle.resolve(self.config, mode=mode, role=role, code="FH")
                self.assertTrue(pinned["choices"][0]["explicit_only"])

    def test_fable_outside_other_pools_and_preset(self):
        config = bundle.load_config(presets=["opus-haiku"])
        for variant in config["variants"]:
            for mode, pool in bundle.mode_pools(config, variant).items():
                self.assertEqual({"FM", "FH", "FX", "FMAX"} & {entry["profile"] for entry in pool},
                                 {"FH"} if mode in {"council-max", "frontier-research", "performance",
                                                    "browser-3d", "complex-3d", "fleet"} else set())
            for code in ("FH", "FX"):
                with self.assertRaisesRegex(ValueError, "outside"):
                    bundle.resolve(config, variant=variant, mode="efficient", code=code)
                with self.assertRaisesRegex(ValueError, "--role-override"):
                    bundle.resolve(config, variant=variant, mode="efficient", code=code, allow_out_of_pool=True)
                result = bundle.resolve(config, variant=variant, mode="efficient", code=code, allow_out_of_pool=True, role_override=True)
                self.assertEqual(result["choices"][0]["model"], "claude-fable-5-2")

    def test_retired_quality_mode_and_sonnet_alias_are_not_selectable(self):
        with self.assertRaisesRegex(ValueError, "retired"):
            bundle.resolve(self.config, mode="amusing")
        with self.assertRaisesRegex(ValueError, "SNH is retired.*CSH"):
            bundle.profile(self.config, "SNH")
        self.assertEqual(bundle.profile(self.config, "CSH")["effort"], "high")
        self.assertNotIn("burn", bundle.resolve(self.config, mode="performance"))

    def test_canonical_mode_names_reject_prior_selectors(self):
        for variant in self.config["variants"]:
            for mode in ("full-council", "high-qual", "Full-Council", "Council"):
                with self.assertRaisesRegex(ValueError, "Unknown routing mode"):
                    bundle.resolve(self.config, variant=variant, mode=mode, role="planning")

    def test_council_eligibility_order_exact_routes_and_authority(self):
        expected = ["SMAX", "OX", "GNX"]
        baseline = deepcopy(self.config)
        for variant in self.config["variants"]:
            self.assertNotIn("council", self.config["variants"][variant]["modes"])
            for design in self.config["designs"]:
                for role in ("research", "planning", "qa", "spec-review"):
                    result = bundle.resolve(self.config, mode="council", role=role, variant=variant, design=design)
                    codes = expected
                    self.assertEqual([c["code"] for c in result["choices"]], codes)
                    self.assertEqual(result["limits"], {"max_parallel_workers": None, "max_external_sessions_per_assignment": None})
                    self.assertNotIn("burn", result)
                    for choice in result["choices"]:
                        catalog = bundle.profile(self.config, choice["code"])
                        self.assertEqual((choice["model"], choice["effort"]), (catalog["model"], catalog["effort"]))
                        if choice["provider"] == "claude":
                            self.assertEqual(choice["execution"], self.config["claude"]["modes"]["implementation"])
                        elif choice["provider"] == "codex":
                            self.assertEqual(choice["execution"], self.config["codex"])
                        else:
                            self.assertTrue(choice["execution"]["adapter_required"])
                for code in expected:
                    for role in ("implementation", "frontend", "integration", "browser"):
                        with self.assertRaisesRegex(ValueError, "role/lifecycle"):
                            bundle.resolve(self.config, mode="council", code=code, role=role, variant=variant, design=design)
                    result = bundle.resolve(self.config, mode="council", code=code, role="implementation",
                                            role_override=True, variant=variant, design=design)
                    self.assertEqual(result["overrides"], {"out_of_pool": False, "role_or_lifecycle": True})
        for overrides, error in [({}, "outside"), ({"allow_out_of_pool": True}, "--role-override")]:
            with self.assertRaisesRegex(ValueError, error):
                bundle.resolve(self.config, mode="council", code="SM", role="planning", **overrides)
        result = bundle.resolve(self.config, mode="council", code="SM", role="planning",
                                allow_out_of_pool=True, role_override=True)
        self.assertEqual(result["choices"][0]["code"], "SM")
        self.assertEqual(self.config, baseline)

    def test_muse_is_external_without_codex_or_claude_execution_settings(self):
        for code, effort in (("MFH", "high"), ("MFX", "xhigh")):
            for design in self.config["designs"]:
                for role in ("qa",):
                    mode = "ui-pro"
                    result = bundle.resolve(self.config, mode=mode, code=code, role=role, final=True, design=design)
                    choice = result["choices"][0]
                    self.assertEqual((choice["provider"], choice["model"], choice["effort"], choice["dispatch"]),
                                     ("muse", "muse-wonder-full-1.0", effort, "external-muse"))
                    self.assertEqual(set(choice["execution"]), {"launch_plan_supported", "adapter_required", "adapter_route_available", "account_access_verified", "notice"})
                    self.assertFalse(choice["execution"]["launch_plan_supported"])
                    self.assertTrue(choice["execution"]["adapter_required"])
                    self.assertNotIn("claude_mode", choice)
                    self.assertEqual(result["overrides"], {"out_of_pool": False, "role_or_lifecycle": False})
        with self.assertRaisesRegex(ValueError, "Unknown provider"):
            bundle.validate(bundle.merge(self.config, {"profiles": {"MFH": {"provider": "unknown"}}}))

    def test_muse_resolution_does_not_impose_other_provider_permissions(self):
        for sandbox, permission_mode in (("read-only", "manual"), ("danger-full-access", "bypassPermissions")):
            config = bundle.merge(self.config, {
                "codex": {"sandbox_by_role": {"implementation": sandbox}},
                "claude": {"modes": {"implementation": {"permission_mode": permission_mode}}}})
            bundle.validate(config)
            before = deepcopy(config)
            for code in ("MFH", "MFX"):
                for variant in config["variants"]:
                    mode = "ui-pro"
                    result = bundle.resolve(config, mode=mode, code=code, role="qa", final=True, variant=variant)
                    expected = bundle.resolve(self.config, mode=mode, code=code, role="qa", final=True, variant=variant)
                    self.assertEqual(result, expected)
            self.assertEqual(config, before)


class PlanTests(unittest.TestCase):
    def setUp(self):
        self.config = bundle.load_config()
        self.cwd = str(ROOT)
        self.prompt = str(Path(__file__))
        self.artifacts = str(ROOT / ".runs/test")

    def plan(self, *, config=None, resume=None, **kwargs):
        resolved = bundle.resolve(config or self.config, **kwargs)
        return bundle.launch_plan(resolved, self.cwd, self.prompt, self.artifacts, resume)

    def test_lean_jobs_drop_unused_listings_only_for_reviewer(self):
        flags = {"--disable-slash-commands", "--strict-mcp-config", "--no-chrome"}
        def argv(config, **kwargs):
            resolved = bundle.resolve(config, **{"mode": "balanced", "code": "OM", **kwargs})
            return bundle.launch_plan(resolved, self.cwd, self.prompt, self.artifacts)["argv"]
        config = bundle.load_config()
        for mode in ("implementation", "orchestration"):
            lean = argv(config, job="Reviewer", claude_mode=mode)
            self.assertLessEqual(flags, set(lean))
            self.assertEqual(lean[lean.index("--tools") + 1], "default")
            self.assertFalse(flags & set(argv(config, job="Builder", claude_mode=mode)))
            self.assertFalse(flags & set(argv(config, job="Visual Critic", code="OH", claude_mode=mode)))
        self.assertLessEqual(flags, set(argv(config, role="qa")))
        # CSH's first Efficient entry is Reviewer; an override for other work is not a review.
        for role in ("implementation", "research"):
            chosen = bundle.resolve(config, mode="efficient", code="CSH", role=role, role_override=True)["choices"][0]
            self.assertNotIn("job", chosen)
            self.assertFalse(flags & set(argv(config, mode="efficient", code="CSH", role=role, role_override=True)), role)
        chosen = bundle.resolve(config, mode="efficient", code="CSH", role="browser", role_override=True)["choices"][0]
        self.assertEqual(chosen["job"], "Browser Operator")
        self.assertFalse(flags & set(argv(config, mode="efficient", code="CSH", role="browser", role_override=True)))
        for job, lean in (("Builder", True), ("Reviewer", False)):  # The launch choice wins over the configured jobs.
            resolved = bundle.resolve(config, mode="balanced", code="OM", job=job)
            args = bundle.launch_plan(resolved, self.cwd, self.prompt, self.artifacts, lean=lean)["argv"]
            self.assertEqual(flags & set(args), flags if lean else set())
        resolved = bundle.resolve(config, mode="balanced", code="OM", job="Reviewer", claude_mode="consultation")
        with self.assertRaisesRegex(ValueError, "consultation settings suppress"):
            bundle.launch_plan(resolved, self.cwd, self.prompt, self.artifacts, lean=False)
        config["claude"]["modes"]["implementation"]["lean_jobs"] = ["Visual Critic"]
        self.assertLessEqual(flags, set(argv(config, job="Visual Critic", code="OH")))
        self.assertFalse(flags & set(argv(config, job="Reviewer")))
        config["claude"]["modes"]["implementation"]["lean_jobs"] = []
        self.assertFalse(flags & set(argv(config, job="Reviewer")))
        config["claude"]["modes"]["implementation"]["lean_jobs"] = ["Unknown job"]
        with self.assertRaisesRegex(ValueError, "Invalid lean_jobs"):
            bundle.validate(config)

    @staticmethod
    def value(args, flag):
        return args[args.index(flag) + 1]

    def test_documented_fable_fallbacks_are_exact_offline_plans_not_pool_expansion(self):
        path = ROOT / "skills/agent-orch-router/references/fable-prompting.md"
        mapping = [tuple(cell.strip() for cell in line.strip("|").split("|"))
                   for line in path.read_text().splitlines()
                   if re.match(r"\| (?:FM|FH|FX|FMAX) \|", line)]
        self.assertEqual(mapping, [("FH", "OX", "claude-opus-5-6", "xhigh"),
                                   ("FX", "OMAX", "claude-opus-5-6", "max")])
        before = deepcopy(self.config)
        for requested, actual, model, effort in mapping:
            self.assertEqual(bundle.profile(self.config, requested)["model"], "claude-fable-5-2")
            for role in ("implementation", "qa"):
                # Efficient contains none of the mapped profiles: the narrow policy exception
                # must be recorded explicitly, not installed into the pool or auto-executed.
                with self.assertRaisesRegex(ValueError, "outside the active pool"):
                    self.plan(mode="efficient", code=actual, role=role)
                plan = self.plan(mode="efficient", code=actual, role=role,
                                 allow_out_of_pool=True, role_override=True)
                self.assertFalse(plan["executes"])
                self.assertEqual(self.value(plan["argv"], "--model"), model)
                self.assertEqual(self.value(plan["argv"], "--effort"), effort)
                self.assertEqual(plan["profile"]["execution"], self.config["claude"]["modes"]["implementation"])
                self.assertIn("--dangerously-skip-permissions", plan["argv"])
        self.assertEqual(self.config, before)

    def test_fleet_fh_usage_fallback_preserves_authority_and_permissions(self):
        for role in ("implementation", "qa"):
            source = bundle.resolve(self.config, mode="fleet", code="FH", role=role, role_override=True)
            target = bundle.resolve(self.config, mode="fleet", code="OX", role=role, role_override=True)
            self.assertEqual(target["role"], source["role"])
            self.assertEqual(target["choices"][0]["execution"], source["choices"][0]["execution"])
            self.assertEqual(target["limits"], source["limits"])

    def test_frontier_fh_fallback_preserves_independent_challenge(self):
        for role in ("qa", "spec-review"):
            source = bundle.resolve(self.config, mode="frontier-research", code="FH", role=role)
            self.assertTrue(source["choices"][0]["independent_review"])
            self.assertTrue(source["choices"][0]["explicit_only"])
            mapped = bundle.resolve(self.config, mode="frontier-research", code="OX", role=role)
            self.assertTrue(mapped["choices"][0]["independent_review"])
            self.assertEqual(mapped["role"], source["role"])
            self.assertEqual(mapped["choices"][0]["execution"], source["choices"][0]["execution"])
            plan = bundle.launch_plan(mapped, self.cwd, self.prompt, self.artifacts)
            self.assertEqual(self.value(plan["argv"], "--model"), "claude-opus-5-6")
            self.assertEqual(self.value(plan["argv"], "--effort"), "xhigh")

    def test_adaptive_orchestration_keeps_exact_eligible_controller(self):
        for mode, code, role in [("efficient", "CSM", "implementation"),
                                 ("balanced", "OM", "implementation"),
                                 ("efficient", "HL", "research"),
                                 ("performance", "FH", "planning"),
                                 ("performance", "OH", "implementation"),
                                 ("performance", "OX", "implementation")]:
            plan = self.plan(mode=mode, code=code, role=role, claude_mode="orchestration")
            profile = bundle.profile(self.config, code)
            for key in ("model", "effort"):
                self.assertEqual(self.value(plan["argv"], "--" + key), profile[key])
            self.assertNotIn("--agents", plan["argv"])
            self.assertNotIn("haiku-worker", plan["work_order_requirement"])
            self.assertIn("at your discretion", plan["work_order_requirement"])
            self.assertIn("assignment-wide limits", plan["work_order_requirement"])
            self.assertIn("explicit user authorization for orchestration", plan["required_checks"])
            self.assertIsNone(plan["timeout_seconds"])
            self.assertIsNone(plan["idle_timeout_seconds"])

    def test_orchestration_plan_requires_assignment_wide_capacity_handoff(self):
        base = bundle.load_config(presets=["opus-haiku"])
        for caps in ({key: None for key in bundle.LIMIT_KEYS},
                     {"max_parallel_workers": 4, "max_external_sessions_per_assignment": 2}):
            config = bundle.merge(base, caps)
            plan = self.plan(config=config, mode="opus-haiku", code="OH",
                             role="implementation", claude_mode="orchestration")
            self.assertFalse(plan["executes"])
            contract = plan["work_order_requirement"]
            for required in ("assignment-wide limits", "allocated delegation capacity",
                             "parent-allocated remaining worker/external-session capacity",
                             "without allocation, return a capacity request instead of launching helpers",
                             "Null/omitted caps impose no allocation gate", "context isolation",
                             "neutral-review requirements", "remaining deadlines"):
                self.assertIn(required, contract)
            self.assertTrue(config["claude"]["modes"]["orchestration"]["nested_delegation"])
            self.assertEqual(bundle.resolve(config)["limits"], caps)

    def test_consultation_tools_and_spawn_restrictions(self):
        plan = self.plan(code="OH", role="qa", claude_mode="consultation")
        args = plan["argv"]
        definitions = json.loads(self.value(args, "--agents"))
        self.assertEqual(definitions["review-worker"]["tools"], ["Read", "Glob", "Grep"])
        self.assertEqual(definitions["consultation-controller"]["tools"][-1], "Agent(review-worker)")
        self.assertNotIn("Agent", definitions["review-worker"]["tools"])
        self.assertIn("--restricted", args)
        self.assertNotIn("--safe-mode", args)
        self.assertNotIn("maxTurns", definitions["review-worker"])
        self.assertEqual(plan["timeout_seconds"], 3600)
        self.assertIsNone(plan["idle_timeout_seconds"])
        self.assertEqual(self.value(args, "--output-format"), "json")

    def test_council_plans_preserve_configurable_permissions_and_lifecycle(self):
        config = bundle.merge(self.config, {"claude": {"modes": {"consultation": {
            "permission_mode": "auto", "restricted": False, "tools": ["Read", "Bash"],
            "timeout_seconds": 120, "reviewer": {"enabled": False}
        }}}})
        bundle.validate(config)
        for code in ("OX", "FH"):
            active = "council-max" if code == "FH" else "council"
            for selected in (self.config, config):
                plan = self.plan(config=selected, mode=active, code=code, role="planning", claude_mode="consultation")
                settings = selected["claude"]["modes"]["consultation"]
                self.assertEqual(self.value(plan["argv"], "--permission-mode"), settings["permission_mode"])
                self.assertEqual(plan["timeout_seconds"], settings["timeout_seconds"])
                self.assertNotIn("--dangerously-skip-permissions", plan["argv"])
                self.assertNotIn("--max-turns", plan["argv"])
                resumed = self.plan(config=selected, mode=active, code=code, role="planning", claude_mode="consultation",
                                    resume="12345678-1234-4234-8234-123456789abc")
                self.assertEqual(resumed["profile"]["execution"], settings)
                self.assertNotIn("--continue", resumed["argv"])
        with self.assertRaisesRegex(ValueError, "No bundled launch adapter for provider muse"):
            self.plan(mode="council-max", code="MFX", role="planning")

    def test_consultation_can_disable_reviewers(self):
        config = bundle.merge(self.config, {"claude": {"modes": {"consultation": {"reviewer": {"enabled": False}}}}})
        plan = self.plan(config=config, code="OH", role="qa", claude_mode="consultation")
        self.assertNotIn("--agents", plan["argv"])
        self.assertEqual(self.value(plan["argv"], "--tools"), "Read,Glob,Grep")

    def test_routed_review_and_authoring_default_to_full_access(self):
        plan = self.plan(mode="efficient", code="CSM")
        self.assertIn("--dangerously-skip-permissions", plan["argv"])
        self.assertEqual(self.value(plan["argv"], "--tools"), "default")
        self.assertNotIn("--restricted", plan["argv"])
        self.assertNotIn("--max-turns", plan["argv"])
        self.assertIsNone(plan["timeout_seconds"])
        self.assertEqual(plan["idle_timeout_seconds"], 3600)
        self.assertEqual(self.value(plan["argv"], "--output-format"), "stream-json")
        self.assertIn("--verbose", plan["argv"])
        self.assertIn("--include-partial-messages", plan["argv"])
        self.assertIn("--forward-subagent-text", plan["argv"])
        self.assertTrue(plan["stdout_file"].endswith("events.jsonl"))
        self.assertTrue(plan["result_file"].endswith("result.json"))
        review = self.plan(code="OH", role="qa")
        self.assertIn("--dangerously-skip-permissions", review["argv"])
        self.assertEqual(self.value(review["argv"], "--tools"), "default")

    def test_idle_window_survives_long_work_but_not_heartbeats(self):
        plan = self.plan(code="OM")
        with patch.object(bundle.time, "monotonic", return_value=0) as clock:
            timer = bundle.ClaudeIdleTimer(plan["idle_timeout_seconds"])
            clock.return_value = 3000
            timer.observe({"type": "stream_event", "event": {"type": "content_block_delta"}})
            clock.return_value = 6000
            timer.observe({"type": "user", "message": {"content": [{"type": "tool_result"}]}})
            clock.return_value = 9000
            timer.observe({"type": "assistant", "parent_tool_use_id": "child", "message": {"content": ["output"]}})
            clock.return_value = 12000
            timer.progress()
            clock.return_value = 15599
            for event in [{"type": "system", "subtype": "api_retry"}, {"type": "keep_alive"},
                          {"type": "tool_progress", "elapsed_time_seconds": 900}]:
                timer.observe(event)
            self.assertEqual(timer.remaining(), 1)
            clock.return_value = 15600
            with self.assertRaises(TimeoutError):
                timer.remaining()
            with self.assertRaises(TimeoutError):
                timer.progress()

    def test_empty_resume_is_an_error_not_a_new_session(self):
        with self.assertRaises(ValueError):
            self.plan(code="OM", resume="")

    def test_idle_and_total_limits_are_independent(self):
        for idle in (None, 900):
            cfg = bundle.merge(self.config, {"claude": {"modes": {"implementation": {
                "timeout_seconds": 7200, "idle_timeout_seconds": idle}}}})
            plan = self.plan(config=cfg, code="OM", resume="12345678-1234-4234-8234-123456789abc")
            self.assertEqual(plan["timeout_seconds"], 7200)
            self.assertEqual(plan["idle_timeout_seconds"], idle)
            self.assertEqual(self.value(plan["argv"], "--output-format"), "stream-json" if idle else "json")

    def test_custom_consultation_approvals_and_reviewer_tools(self):
        config = bundle.merge(self.config, {"claude": {"modes": {"consultation": {
            "permission_mode": "auto", "tools": "default", "restricted": False,
            "allowed_tools": ["Bash(python -m pytest *)"], "disallowed_tools": ["Write"],
            "permission_prompts": "host", "reviewer": {"tools": ["Read", "Bash"], "permission_mode": "manual"}
        }}}})
        bundle.validate(config)
        plan = self.plan(config=config, code="OH", role="qa", claude_mode="consultation")
        args = plan["argv"]
        definitions = json.loads(self.value(args, "--agents"))
        self.assertEqual(self.value(args, "--tools"), "default")
        self.assertEqual(self.value(args, "--permission-mode"), "auto")
        self.assertEqual(definitions["review-worker"]["tools"], ["Read", "Bash"])
        self.assertEqual(definitions["review-worker"]["permissionMode"], "manual")
        self.assertIn("--disallowedTools", args)
        self.assertIn("Bash(python -m pytest *)", args)
        self.assertNotIn("--restricted", args)
        self.assertIn("configured host permission responder is available", plan["required_checks"])

    def test_configured_implementation_can_use_narrower_permissions(self):
        config = bundle.merge(self.config, {"claude": {"modes": {"implementation": {"permission_mode": "auto"}}}})
        plan = self.plan(config=config, mode="efficient", code="CSM")
        self.assertEqual(self.value(plan["argv"], "--permission-mode"), "auto")
        self.assertNotIn("--dangerously-skip-permissions", plan["argv"])

    def test_codex_permissions_and_deadline_are_independent_configuration(self):
        config = bundle.merge(self.config, {"codex": {"sandbox_by_role": {"qa": "workspace-write"}, "approval_policy": "on-request", "timeout_seconds": 88}})
        plan = self.plan(config=config, code="SX", role="qa", design="claude-first")
        self.assertEqual(self.value(plan["argv"], "--sandbox"), "workspace-write")
        self.assertIn('approval_policy="on-request"', plan["argv"])
        self.assertEqual(plan["timeout_seconds"], 88)
        config["codex"]["bypass_approvals_and_sandbox"] = True
        bypass = self.plan(config=config, code="SX", role="qa", design="claude-first")
        self.assertIn("--dangerously-bypass-approvals-and-sandbox", bypass["argv"])
        self.assertNotIn("--sandbox", bypass["argv"])

    def test_preset_has_no_timeout_or_turn_cap_and_exact_worker(self):
        config = bundle.load_config(presets=["opus-haiku"])
        plan = self.plan(config=config, mode="opus-haiku", code="OH", claude_mode="orchestration")
        definitions = json.loads(self.value(plan["argv"], "--agents"))
        worker = definitions["haiku-worker"]
        self.assertEqual((worker["model"], worker["effort"]), ("claude-haiku-5-5", "xhigh"))
        self.assertNotIn("tools", worker)
        self.assertNotIn("maxTurns", worker)
        self.assertIsNone(plan["timeout_seconds"])
        self.assertIn("--dangerously-skip-permissions", plan["argv"])
        self.assertNotIn("--restricted", plan["argv"])
        self.assertIn("explicit assignment-level permission-bypass authorization", plan["required_checks"])

    def test_explicit_turn_limit_and_leaf_worker_setting(self):
        config = bundle.load_config(presets=["opus-haiku"])
        settings = config["claude"]["modes"]["orchestration"]
        settings.update(max_turns=12, timeout_seconds=120, nested_delegation=False)
        plan = self.plan(config=config, mode="opus-haiku", code="OH", claude_mode="orchestration")
        worker = json.loads(self.value(plan["argv"], "--agents"))["haiku-worker"]
        self.assertEqual(worker["disallowedTools"], ["Agent"])
        self.assertEqual(worker["maxTurns"], 12)
        self.assertEqual(self.value(plan["argv"], "--max-turns"), "12")
        self.assertEqual(plan["timeout_seconds"], 120)

    def test_resume_is_exact_and_keeps_mode_flags(self):
        session_id = "12345678-1234-4234-8234-123456789abc"
        plan = self.plan(code="OH", role="qa", claude_mode="consultation", resume=session_id)
        self.assertEqual(self.value(plan["argv"], "--resume"), session_id)
        self.assertNotIn("--session-id", plan["argv"])
        self.assertNotIn("--continue", plan["argv"])
        self.assertIn("--restricted", plan["argv"])
        with self.assertRaises(ValueError):
            self.plan(code="OH", role="qa", resume="latest")

    def test_external_codex_defaults_to_full_access_and_honors_narrower_sandbox(self):
        plan = self.plan(code="AM", design="claude-first")
        self.assertEqual(plan["argv"][:2], ["codex", "exec"])
        self.assertEqual(self.value(plan["argv"], "--sandbox"), "danger-full-access")
        self.assertNotIn("--dangerously-bypass-approvals-and-sandbox", plan["argv"])
        self.assertTrue(plan["stdout_file"].endswith("events.jsonl"))
        readonly = self.plan(config=bundle.merge(self.config, {"codex": {"sandbox_by_role": {"qa": "read-only"}}}),
                             code="SX", role="qa", design="claude-first")
        self.assertEqual(self.value(readonly["argv"], "--sandbox"), "read-only")

    def test_retired_codex_and_codex_resume_fail_without_fake_support(self):
        with self.assertRaisesRegex(ValueError, "retired"):
            self.plan(code="SMF", design="claude-first")
        with self.assertRaisesRegex(ValueError, "resume"):
            self.plan(code="AM", design="claude-first", resume="12345678-1234-4234-8234-123456789abc")

    def test_standard_launch_plans_preserve_exact_codex_model_effort(self):
        for code, item in self.config["profiles"].items():
            if item["provider"] != "codex" or not item.get("executable", True):
                continue
            plan = self.plan(code=code, allow_out_of_pool=True, role_override=True, design="claude-first")
            self.assertEqual(self.value(plan["argv"], "--model"), item["model"])
            self.assertIn("model_reasoning_effort=" + json.dumps(item["effort"]), plan["argv"])
            self.assertEqual(plan["profile"]["service_tier"], "standard")
            self.assertIn("Standard service tier on the actual route", plan["required_checks"])
            self.assertNotIn("--fast", plan["argv"])

    def test_burn_plan_retains_scope_and_preset_compatibility(self):
        for mode, code, design in [("codex-burn", "SH", "claude-first"), ("claude-burn", "CSH", "codex-first")]:
            plan = self.plan(mode=mode, code=code, design=design, burn_account="work-account", burn_endpoint="reset")
            self.assertEqual(plan["burn"]["provider"], "codex" if code == "SH" else "claude")
            self.assertEqual(plan["burn"]["endpoint"], "reset")
        exception = self.plan(mode="codex-burn", code="OH", role="qa", allow_out_of_pool=True, role_override=True,
                              burn_account="codex-work", burn_endpoint="reset")
        self.assertTrue(exception["burn"]["out_of_provider_exception"])
        self.assertIn("explicit cross-provider exception uses a separate account route, not the selected burn account",
                      exception["required_checks"])
        config = bundle.load_config(presets=["opus-haiku"])
        plan = self.plan(config=config, mode="claude-burn", code="OH", role="qa", claude_mode="orchestration",
                         burn_account="claude-work", burn_endpoint="queue end")
        self.assertIsNone(plan["timeout_seconds"])
        self.assertEqual(json.loads(self.value(plan["argv"], "--agents"))["haiku-worker"]["effort"], "xhigh")
        with self.assertRaisesRegex(ValueError, "cannot control"):
            self.plan(config=config, mode="claude-burn", code="CSH", claude_mode="orchestration",
                      burn_account="claude-work", burn_endpoint="queue end")

    def test_cli_burn_requirements_and_migration_errors(self):
        command = [sys.executable, str(ROOT / "scripts/bundle.py"), "resolve"]
        for extra, message in [(["--mode", "fast"], "retired"), (["--mode", "tokenburn"], "retired"),
                               (["--profile", "CMAX"], "retired"), (["--mode", "codex-burn"], "burn-account")]:
            result = subprocess.run(command + extra, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(message, result.stderr)
        for mode in ("codex-burn", "claude-burn", "gemini-burn"):
            result = subprocess.run(command + ["--mode", mode, "--burn-account", "work", "--burn-endpoint", "queue end"],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)["burn"]["account"], "work")

    def test_cli_requires_both_out_of_pool_exception_flags(self):
        command = [sys.executable, str(ROOT / "scripts/bundle.py"), "resolve", "--mode", "codex-burn",
                   "--profile", "OH", "--role", "qa", "--burn-account", "work", "--burn-endpoint", "queue end"]
        for flags, message in [(["--allow-out-of-pool"], "--role-override"), (["--role-override"], "outside")]:
            result = subprocess.run(command + flags, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(message, result.stderr)
        result = subprocess.run(command + ["--allow-out-of-pool", "--role-override"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        resolved = json.loads(result.stdout)
        self.assertEqual(resolved["overrides"], {"out_of_pool": True, "role_or_lifecycle": True})
        self.assertTrue(resolved["burn"]["out_of_provider_exception"])

    def test_missing_paths_and_multiple_choices_fail(self):
        resolved = bundle.resolve(self.config, code="OH", role="qa")
        with self.assertRaises(ValueError):
            bundle.launch_plan(resolved, self.cwd, "/nonexistent-prompt", self.artifacts)
        with self.assertRaises(ValueError):
            bundle.launch_plan(bundle.resolve(self.config), self.cwd, self.prompt, self.artifacts)

    def test_planning_does_not_create_artifacts(self):
        with tempfile.TemporaryDirectory() as directory:
            artifacts = Path(directory) / "not-created"
            resolved = bundle.resolve(self.config, code="OH", role="qa")
            plan = bundle.launch_plan(resolved, self.cwd, self.prompt, str(artifacts))
            self.assertFalse(plan["executes"])
            self.assertFalse(artifacts.exists())

    def test_cli_is_offline_json(self):
        result = subprocess.run([sys.executable, str(ROOT / "scripts/bundle.py"), "validate"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(json.loads(result.stdout)["valid"])

    def test_native_routes_never_generate_external_cli_plans(self):
        for variant, design, code in [("codex-primary", "codex-first", "AM"),
                                       ("codex-primary", "claude-first", "OM")]:
            with self.assertRaisesRegex(ValueError, "Native routes require"):
                self.plan(variant=variant, design=design, code=code)

    def test_muse_launch_plans_fail_closed_for_both_controller_designs(self):
        for code in ("MFH", "MFX"):
            for design in self.config["designs"]:
                with self.assertRaisesRegex(ValueError, "No bundled launch adapter for provider muse"):
                    self.plan(mode="ui-pro", code=code,
                              role="qa", final=True, design=design)
        for action in ("codex-plan", "claude-plan"):
            result = subprocess.run([sys.executable, str(ROOT / "scripts/bundle.py"), action,
                                     "--mode", "ui-pro", "--profile", "MFH", "--role", "qa", "--final-review",
                                     "--cwd", self.cwd, "--prompt-file", self.prompt, "--artifacts", self.artifacts],
                                    capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Profile provider does not match", result.stderr)
            self.assertEqual(result.stdout, "")

    def test_fable_explicit_launch_uses_exact_profile_and_existing_permissions(self):
        for variant in self.config["variants"]:
            for code, effort in [("FH", "high"), ("FX", "xhigh")]:
                plan = self.plan(variant=variant, code=code, role="frontend", allow_out_of_pool=True, role_override=True)
                self.assertEqual(self.value(plan["argv"], "--model"), "claude-fable-5-2")
                self.assertEqual(self.value(plan["argv"], "--effort"), effort)
                self.assertIsNone(plan["timeout_seconds"])
                self.assertEqual(plan["idle_timeout_seconds"], 3600)
                self.assertIn("--dangerously-skip-permissions", plan["argv"])

    def test_cli_variant_bias_and_preset_combinations(self):
        command = [sys.executable, str(ROOT / "scripts/bundle.py")]
        for variant in self.config["variants"]:
            for preset in ([], ["--preset", "opus-haiku"]):
                result = subprocess.run(command + ["validate", "--variant", variant, *preset], capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(result.stdout)["variant"], variant)
        result = subprocess.run(command + ["resolve", "--variant", "codex-primary", "--design", "claude-first",
                                           "--profile", "OM", "--bias", "high"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        resolved = json.loads(result.stdout)
        self.assertEqual(resolved["choices"][0]["dispatch"], "native-claude")
        self.assertEqual(resolved["choices"][0]["effort"], "medium")
        self.assertEqual(resolved["selection_bias"], "high")

    def test_local_markdown_links_resolve(self):
        for source in public_markdown():
            for target in re.findall(r"\[[^\]]*\]\(([^)]+)\)", source.read_text()):
                if target.startswith(("https://", "http://")):
                    continue
                filename, _, anchor = target.partition("#")
                path = source.parent / filename if filename else source
                self.assertTrue(path.exists(), f"Broken link in {source.relative_to(ROOT)}: {target}")
                if anchor:
                    headings = re.findall(r"^#+ (.+)$", path.read_text(), re.M)
                    slugs = {re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-") for h in headings}
                    self.assertIn(anchor, slugs, f"Broken heading in {source.relative_to(ROOT)}: {target}")

    def test_documented_bundle_commands_are_valid_offline(self):
        for source in public_markdown():
            for line in source.read_text().splitlines():
                if not line.startswith("python3 scripts/bundle.py "):
                    continue
                args = shlex.split(line)
                args[0] = sys.executable
                args = [self.prompt if arg == "$run_dir/task.txt" else arg.replace("$run_dir", self.artifacts) for arg in args]
                result = subprocess.run(args, cwd=ROOT, capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, f"{source.relative_to(ROOT)}: {line}\n{result.stderr}")
                output = json.loads(result.stdout)
                if args[2].endswith("-plan"):
                    self.assertFalse(output["executes"])

    def test_direct_companion_defaults_and_explicit_implementation(self):
        for extra, expected_mode in [([], "consultation"), (["--role", "qa"], "consultation"),
                                     (["--role", "implementation"], "implementation")]:
            command = [sys.executable, str(ROOT / "scripts/bundle.py"), "claude-plan", "--direct",
                       "--cwd", self.cwd, "--prompt-file", self.prompt, "--artifacts", self.artifacts, *extra]
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            plan = json.loads(result.stdout)
            self.assertEqual(plan["profile"]["model"], "claude-opus-5-6")
            self.assertEqual(plan["profile"]["claude_mode"], expected_mode)
            self.assertFalse(plan["executes"])

    def test_direct_cannot_be_combined_with_an_active_router_mode(self):
        command = [sys.executable, str(ROOT / "scripts/bundle.py"), "claude-plan", "--direct", "--mode", "balanced"]
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("does not use a router", result.stderr)


if __name__ == "__main__":
    unittest.main()
