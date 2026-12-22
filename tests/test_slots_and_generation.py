"""Behavioral invariants for registry bindings and generated native instructions."""

from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("render_router_tests", ROOT / "scripts/render_docs.py")
renderer = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(renderer)
bundle = renderer.bundle


class SlotTests(unittest.TestCase):
    def setUp(self):
        self.config = bundle.load_config()

    def test_exact_frontier_and_disjoint_specialist_catalogs(self):
        self.assertEqual(self.config["catalogs"]["frontier"],
                         "LL LM TH AL TX SM SH SX SMAX CSH OM OH OX OMAX".split())
        self.assertEqual(len(self.config["catalogs"]["specialists"]), 11)
        self.assertEqual(len(self.config["catalogs"]["conditional"]), 3)
        all_codes = [c for group in self.config["catalogs"].values() for c in group]
        self.assertEqual(len(all_codes), len(set(all_codes)))
        self.assertEqual(set(all_codes), set(self.config["profiles"]))

    def test_retired_aliases_and_current_catalog_identity(self):
        for code in ("L", "CNH", "SNX", "SNMAX", "HK"):
            with self.subTest(code=code), self.assertRaises(ValueError):
                bundle.profile(self.config, code)
        self.assertEqual(bundle.profile(self.config, "LMAX")["effort"], "max")
        self.assertEqual(bundle.profile(self.config, "GHM")["model"], "gemini-helium")
        self.assertEqual(bundle.profile(self.config, "CSH")["model"], "claude-sonnet-5-6")

    def test_role_modes_preserve_order_jobs_and_exact_choices(self):
        for mode, jobs in self.config["role_modes"].items():
            for job, codes in jobs.items():
                role = ("browser" if job == "Browser Operator" else
                        "qa" if job in {"Reviewer", "Visual Critic", "Technical Reviewer"} else
                        "planning" if job in {"Architect", "UI Designer"} else
                        "research" if job in {"Scout", "Investigator"} else "implementation")
                for variant in self.config["variants"]:
                    with self.subTest(mode=mode, job=job, variant=variant):
                        result = bundle.resolve(self.config, mode=mode, job=job, role=role, variant=variant)
                        self.assertEqual([c["code"] for c in result["choices"]], codes)
                        self.assertTrue(all(c["job"] == job and c["funding_route"] for c in result["choices"]))
                        for code in codes:
                            exact, = bundle.resolve(self.config, mode=mode, job=job, role=role,
                                                    code=code, variant=variant)["choices"]
                            self.assertEqual((exact["job"], exact["code"]), (job, code))

    def test_role_mode_default_job_and_explicit_profile(self):
        result = bundle.resolve(self.config, mode="balanced", role="implementation")
        self.assertTrue(result["choices"])
        self.assertEqual({c["job"] for c in result["choices"]}, {"Builder"})
        for role in ("implementation", "research", "planning", "qa", "browser"):
            self.assertTrue(bundle.resolve(self.config, mode="balanced", role=role)["choices"])
        exact, = bundle.resolve(self.config, mode="balanced", role="implementation", code="SX")["choices"]
        self.assertEqual(exact["code"], "SX")
        with self.assertRaises(ValueError):
            bundle.resolve(self.config, mode="balanced", job="not-a-job", role="implementation")

    def test_fleet_slot_fences_and_review_authority(self):
        pool = bundle.mode_pools(self.config)["fleet"]
        self.assertEqual([e["profile"] for e in pool],
                         "GHM GNM GNH GNX SM SH SX OM OH OX AL AX FH".split())
        browser, = bundle.resolve(self.config, mode="fleet", role="browser")["choices"]
        self.assertEqual((browser["slot"], browser["code"]), ("browser", "AL"))
        reviewer, = bundle.resolve(self.config, mode="fleet", slot="claude-deep-review", role="qa")["choices"]
        self.assertTrue(reviewer["independent_review"])
        with self.assertRaisesRegex(ValueError, "role/lifecycle"):
            bundle.resolve(self.config, mode="fleet", slot="claude-deep-review", role="implementation")

    def test_role_mode_review_is_provider_independent(self):
        for provider in ("codex", "claude", "gemini"):
            result = bundle.resolve(self.config, mode="balanced", job="Reviewer",
                                    role="qa", author_provider=provider)
            self.assertTrue(result["choices"])
            self.assertNotEqual(result["choices"][0]["provider"], provider)
            self.assertEqual({c["code"] for c in result["choices"]}, {"GNH", "SX", "OM"})

    def test_neon_uses_only_the_subscription_route(self):
        no_subscription = bundle.merge(self.config, {"adapters": {
            "gemini:antigravity_subscription": {"verified": False}, "gemini:public_api": {"verified": True}}})
        for mode, code, effort in (("balanced", "GNH", "high"), ("efficient", "GHH", "high"),
                                   ("performance", "GNX", "xhigh"), ("frontier-research", "GNX", "xhigh")):
            kwargs = dict(mode=mode, role="research")
            self.assertIn(code, [e["code"] for e in bundle.resolve(self.config, **kwargs)["choices"]])
            self.assertIn(code, bundle.resolve(no_subscription, **kwargs)["unavailable_profiles"])
            exact, = bundle.resolve(no_subscription, code=code, **kwargs)["choices"]
            expected_model = "gemini-helium-" if code == "GHH" else "gemini-4-neon-"
            self.assertEqual(exact["cli_model_id"], expected_model + effort)
            self.assertFalse(exact["execution"]["adapter_route_available"])
            self.assertFalse(exact["execution"]["account_access_verified"])

    def test_council_fast_required_seats_and_route_loss(self):
        config = bundle.merge(self.config, {"funding": {"claude-code": "reserve"}})
        for design in config["designs"]:
            for role in ("research", "planning", "qa", "spec-review"):
                result = bundle.resolve(config, mode="council-fast", role=role, design=design)
                self.assertEqual([(c["code"], c["provider"], c["effort"]) for c in result["choices"]],
                                 [("SX", "codex", "xhigh"), ("OM", "claude", "medium"),
                                  ("GNM", "gemini", "medium")])
        for seat in ("SX", "OM", "GNM"):
            disabled = bundle.merge(config, {"disabled_profiles": [seat]})
            result = bundle.resolve(disabled, mode="council-fast", role="planning")
            self.assertEqual(result["unavailable_profiles"], [seat])
            self.assertEqual({c["code"] for c in result["choices"]}, {"SX", "OM", "GNM"} - {seat})

    def test_council_max_exact_pool_and_optional_muse_in_standard_council(self):
        expected = "SMAX OX GNX FH AX MFX".split()
        for disabled in (["FH"], ["MFX"], ["FH", "MFX"]):
            config = bundle.merge(self.config, {"disabled_profiles": disabled})
            result = bundle.resolve(config, mode="council-max", role="planning")
            self.assertEqual([c["code"] for c in result["choices"]], [c for c in expected if c not in disabled])
            self.assertEqual(result["unavailable_profiles"], disabled)
        unavailable = bundle.merge(self.config, {"adapters": {
            "gemini:public_api": {"verified": True},
            "gemini:antigravity_subscription": {"verified": False},
            "muse:muse_code_subscription": {"verified": False},
        }})
        for variant in self.config["variants"]:
            self.assertEqual([e["profile"] for e in bundle.mode_pools(self.config, variant)["council-max"]], expected)
            for design in self.config["designs"]:
                kwargs = dict(variant=variant, design=design)
                for role in ("research", "planning", "qa", "spec-review"):
                    result = bundle.resolve(self.config, mode="council-max", role=role, **kwargs)
                    self.assertEqual([c["code"] for c in result["choices"]], expected)
                    self.assertNotIn("unavailable_profiles", result)
                hard = bundle.resolve(unavailable, mode="council-max", role="planning", **kwargs)
                self.assertEqual(hard["unavailable_profiles"], ["GNX", "MFX"])
                default = bundle.resolve(unavailable, mode="council", role="planning", **kwargs)
                self.assertEqual(default["unavailable_profiles"], ["GNX"])
                muse, = bundle.resolve(self.config, mode="council-max", code="MFX", role="planning", **kwargs)["choices"]
                self.assertEqual(muse["code"], "MFX")
                neon, = bundle.resolve(self.config, mode="council-max", code="GNX", role="planning", **kwargs)["choices"]
                self.assertEqual(neon["cli_model_id"], "gemini-4-neon-xhigh")
                self.assertEqual(neon["dispatch"], "external-gemini")
                self.assertFalse(neon["execution"]["account_access_verified"])
                with self.assertRaisesRegex(ValueError, "No eligible profile"):
                    bundle.resolve(self.config, mode="council-max", role="implementation", **kwargs)

    def test_frontier_research_exact_bindings_and_role_fences_across_hosts(self):
        roles = {"research": ["AMAX", "GNX", "GNH"], "planning": ["AMAX", "GNX", "GNH"],
                 "qa": ["OX", "SX", "GNH"], "spec-review": ["OX", "GNH"],
                 "implementation": ["SX"], "integration": ["SX"]}
        for variant in self.config["variants"]:
            pool = bundle.mode_pools(self.config, variant)["frontier-research"]
            modes = [e["profile"] for e in pool]
            self.assertEqual(modes, "AMAX GNX OX FH SX GNH".split())
            self.assertEqual([e["profile"] for e in pool if e.get("independent_review")], ["OX", "FH"])
            self.assertEqual([e["profile"] for e in pool if e.get("escalation")], ["GNH"])
            for design in self.config["designs"]:
                kwargs = dict(mode="frontier-research", variant=variant, design=design)
                for role in self.config["roles"]:
                    if role not in roles:
                        with self.assertRaisesRegex(ValueError, "No eligible profile"):
                            bundle.resolve(self.config, role=role, **kwargs)
                        continue
                    self.assertEqual([c["code"] for c in bundle.resolve(self.config, role=role, **kwargs)["choices"]], roles[role])
                    explicit = {"FH"} if role in ("qa", "spec-review") else set()
                    for code in set(modes) - set(roles[role]) - explicit:
                        with self.assertRaisesRegex(ValueError, "role/lifecycle"):
                            bundle.resolve(self.config, code=code, role=role, **kwargs)

    def test_frontier_research_rebinding_preserves_review_and_configurable_permissions(self):
        changed = bundle.merge(self.config, {
            "bindings": {"shared": {"frontier-research": {"frontier-reviewer": "SMAX"}}},
            "adapters": {"muse:muse_code_subscription": {"verified": False}},
            "codex": {"approval_policy": "on-request"},
            "claude": {"modes": {"implementation": {"permission_mode": "acceptEdits"}}},
            "max_parallel_workers": 2, "max_external_sessions_per_assignment": 1})
        reviewer = bundle.resolve(changed, mode="frontier-research", slot="frontier-reviewer", role="qa")["choices"][0]
        self.assertEqual(reviewer["code"], "SMAX")
        self.assertTrue(reviewer["independent_review"])
        self.assertEqual(reviewer["execution"]["approval_policy"], "on-request")
        with self.assertRaisesRegex(ValueError, "role/lifecycle"):
            bundle.resolve(changed, mode="frontier-research", slot="frontier-reviewer", role="implementation")
        result = bundle.resolve(changed, mode="frontier-research", role="qa")
        self.assertNotIn("unavailable_profiles", result)
        self.assertEqual(result["limits"], {"max_parallel_workers": 2, "max_external_sessions_per_assignment": 1})
        claude = bundle.resolve(self.config | {"claude": changed["claude"]},
                                mode="frontier-research", code="FH", role="qa", claude_mode="implementation")["choices"][0]
        self.assertEqual(claude["execution"]["permission_mode"], "acceptEdits")
        self.assertTrue(claude["independent_review"])
        explicit = bundle.resolve(changed, mode="council-max", code="MFX", role="research")["choices"][0]
        self.assertFalse(explicit["execution"]["adapter_route_available"])
        self.assertFalse(explicit["execution"]["launch_plan_supported"])

    def test_provider_flag_cannot_enable_or_substitute_a_different_access_route(self):
        broad = bundle.merge(self.config, {"adapters": {"muse": {"verified": True}}})
        self.assertFalse(bundle.adapter_available(broad, bundle.profile(broad, "EX")))
        self.assertTrue(bundle.adapter_available(broad, bundle.profile(broad, "MFX")))
        api_only = bundle.merge(broad, {"adapters": {"muse:public_api_standard": {"verified": True},
                                                     "muse:muse_code_subscription": {"verified": False}}})
        self.assertTrue(bundle.adapter_available(api_only, bundle.profile(api_only, "EX")))
        self.assertFalse(bundle.adapter_available(api_only, bundle.profile(api_only, "MFX")))
        council = bundle.resolve(api_only, mode="council-max", role="research")
        self.assertIn("MFX", council["unavailable_profiles"])
        self.assertNotIn("EX", [c["code"] for c in council["choices"]])
        exact = bundle.resolve(api_only, mode="council-max", code="MFX", role="research")["choices"][0]
        self.assertEqual(exact["model"], "muse-wonder-full-1.0")
        self.assertFalse(exact["execution"]["adapter_route_available"])

    def test_3d_dispatch_routes_follow_host_and_keep_user_limits(self):
        changed = bundle.merge(self.config, {"max_parallel_workers": 2, "max_external_sessions_per_assignment": 2})
        for mode, codex, claude in (("browser-3d", "SM", "OM"), ("complex-3d", "SH", "OH")):
            for design, codex_route, claude_route in (
                ("codex-first", "native-codex", "external-claude"),
                ("claude-first", "external-codex", "native-claude"),
                ("claude-plugin", "native-codex", "native-claude"),
            ):
                with self.subTest(mode=mode, design=design):
                    result = bundle.resolve(changed, mode=mode, design=design)
                    choices = {choice["code"]: choice for choice in result["choices"]}
                    self.assertEqual(choices[codex]["dispatch"], codex_route)
                    self.assertEqual(choices[claude]["dispatch"], claude_route)
                    if design == "claude-plugin":
                        self.assertEqual(choices[codex]["agent"], f"agent-orch:codex-{codex.lower()}")
                        self.assertEqual(choices[claude]["agent"], f"agent-orch:claude-{claude.lower()}")
                    self.assertEqual(result["limits"],
                                     {"max_parallel_workers": 2, "max_external_sessions_per_assignment": 2})

    def test_mode_specific_fit_preserves_review_scope_and_authority(self):
        for mode, code, fragment in (("council", "OX", "Required decision member"),
                                     ("frontier-research", "OX", "Challenge the evidence")):
            entry = next(e for e in bundle.mode_pools(self.config)[mode] if e["profile"] == code)
            self.assertIn(fragment, entry["fit"])
            self.assertIn("qa", entry["roles"])
            bundle.resolve(self.config, mode=mode, code=code, role="qa")
            with self.assertRaisesRegex(ValueError, "role/lifecycle"):
                bundle.resolve(self.config, mode=mode, code=code, role="implementation")

    def test_cmax_migration_requires_explicit_effort_selection(self):
        with self.assertRaisesRegex(ValueError, "CSX \\(XHigh\\) or CSMAX \\(Max\\).*explicitly"):
            bundle.profile(self.config, "CMAX")
        self.assertEqual(bundle.profile(self.config, "CSX")["effort"], "xhigh")
        self.assertEqual(bundle.profile(self.config, "CSMAX")["effort"], "max")

    def collision_config(self):
        c = deepcopy(self.config)
        c["slots"].update(author={"description": "Author a scoped change."}, reviewer={"description": "Review a completed candidate."})
        c["modes"]["collision"] = [{"slot": "author", "roles": ["implementation"]},
                                    {"slot": "reviewer", "roles": ["qa"], "one_off_only": True, "independent_review": True}]
        c["bindings"]["shared"]["collision"] = {"author": "SM", "reviewer": "SM"}
        return bundle.validate(c)

    def test_model_collision_does_not_merge_role_lifecycle_or_authority(self):
        c = self.collision_config()
        author = bundle.resolve(c, mode="collision", slot="author")["choices"][0]
        self.assertNotIn("independent_review", author)
        reviewer = bundle.resolve(c, mode="collision", slot="reviewer", role="qa")["choices"][0]
        self.assertTrue(reviewer["independent_review"])
        for kwargs in ({"slot": "reviewer", "role": "implementation"},
                       {"slot": "author", "role": "qa"},
                       {"slot": "reviewer", "role": "qa", "assignment_kind": "controller"}):
            with self.assertRaisesRegex(ValueError, "role/lifecycle"):
                bundle.resolve(c, mode="collision", **kwargs)
        for role, slot in (("implementation", "author"), ("qa", "reviewer")):
            choices = bundle.resolve(c, mode="collision", code="SM", role=role)["choices"]
            self.assertEqual(len(choices), 1)
            self.assertEqual(choices[0]["slot"], slot)

    def test_same_model_two_eligible_slots_keep_identity_but_exact_profile_is_one_target(self):
        c = self.collision_config()
        c["modes"]["collision"][1]["roles"] = ["implementation", "qa"]
        choices = bundle.resolve(c, mode="collision")["choices"]
        self.assertEqual([x["slot"] for x in choices], ["author", "reviewer"])
        exact = bundle.resolve(c, mode="collision", code="SM")["choices"]
        self.assertEqual(len(exact), 1)
        self.assertEqual(exact[0]["slot"], "author")
        self.assertNotIn("independent_review", exact[0])
        plan = bundle.launch_plan(bundle.resolve(c, mode="collision", code="SM", design="claude-first"), ROOT, __file__, ROOT / ".runs/test")
        self.assertEqual(plan["profile"]["effort"], "medium")

    def test_unknown_binding_duplicate_slot_and_unknown_slot_fail(self):
        for patch in ({"bindings": {"shared": {"frontier-research": {"hard": "UNKNOWN"}}}},
                      {"bindings": {"shared": {"frontier-research": {"UNKNOWN": "SM"}}}},
                      {"modes": {"collision": [{"slot": "general"}, {"slot": "general"}]}}):
            with self.assertRaises(ValueError):
                bundle.validate(bundle.merge(self.config, patch))
        with self.assertRaisesRegex(ValueError, "Unknown slot"):
            bundle.resolve(self.config, slot="unknown")
        with self.assertRaisesRegex(ValueError, "retired"):
            bundle.resolve(self.config, mode="hiq")

    def test_unsupported_providers_cannot_automatically_enter_through_legacy_pool(self):
        c = bundle.merge(self.config, {"modes": {"unverified": [{"profile": "GCM"}]}})
        with self.assertRaisesRegex(ValueError, "verified adapter"):
            bundle.resolve(c, mode="unverified")
        for code in ("GCM", "EX", "MFMAX", "KK31", "CYBER"):
            exact = bundle.resolve(self.config, code=code, allow_out_of_pool=True, role_override=True)
            self.assertEqual(exact["choices"][0]["code"], code)
            with self.assertRaisesRegex(ValueError, "adapter|Documentary"):
                bundle.launch_plan(exact, ROOT, __file__, ROOT / ".runs/test")


class GenerationTests(unittest.TestCase):
    def test_committed_generated_blocks_match_registry(self):
        self.assertEqual(renderer.render(bundle.load_config(), ROOT / "skills/agent-orch-router", check=True), [])

    def test_overlay_drives_generation_and_drift_check(self):
        config = bundle.merge(bundle.load_config(), {"role_modes": {"balanced": {"Builder": ["SX", "GNH", "OM"]}}})
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "mode.md"
            target.write_text("Workflow stays.\n<!-- BEGIN GENERATED:pool:balanced -->\nstale\n<!-- END GENERATED:pool:balanced -->\n")
            with self.assertRaisesRegex(ValueError, "differ"):
                renderer.render(config, root, check=True)
            renderer.render(config, root)
            self.assertIn("Builder |", target.read_text())
            self.assertIn("SX", target.read_text())
            self.assertTrue(target.read_text().startswith("Workflow stays."))
            self.assertEqual(renderer.render(config, root, check=True), [])
            target.write_text(target.read_text().replace("SX", "SM", 1))
            with self.assertRaisesRegex(ValueError, "differ"):
                renderer.render(config, root, check=True)

    def test_explicit_private_registry_does_not_read_public_defaults(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            registry = root / "private.json"
            registry.write_text(json.dumps({"profiles": {"PRIVATE": {"provider": "codex", "model": "private-only", "effort": "low"}},
                                            "catalogs": {"frontier": ["PRIVATE"]}}))
            target = root / "SKILL.md"
            target.write_text("<!-- BEGIN GENERATED:catalog-frontier -->\nstale\n<!-- END GENERATED:catalog-frontier -->\n")
            command = [sys.executable, str(ROOT / "scripts/render_docs.py"), "--config", str(registry), "--root", str(root), "--skill-root", str(root)]
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("private-only", target.read_text())
            self.assertNotIn("gpt-6", target.read_text())


if __name__ == "__main__":
    unittest.main()
