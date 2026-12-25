"""Offline configuration and launch-contract tests. No model subprocesses."""

import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("bundle", ROOT / "scripts/bundle.py")
bundle = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(bundle)


class PreferenceTests(unittest.TestCase):
    def load(self, prefs):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "prefs.json"
            path.write_text(json.dumps(prefs))
            return bundle.load_config(preferences=path)

    def test_order_and_reviewer_diversity_before_reserve(self):
        cfg = self.load({"funding": {"claude-code": "reserve", "gemini": "disabled"}})
        for author, expected in [(None, ["SX", "OM"]), ("codex", ["OM", "SX"])]:
            result = bundle.resolve(cfg, job="Reviewer", author_provider=author)
            self.assertEqual([item["code"] for item in result["choices"]], expected)
            self.assertEqual(result["unavailable_profiles"], ["GNH"])
        with self.assertRaisesRegex(ValueError, "Disabled"):
            bundle.resolve(cfg, job="Reviewer", code="GNH")

    def test_reorder_one_job_and_fail_closed(self):
        cfg = self.load({"role_modes": {"balanced": {"Builder": ["OM", "GNH", "SH"]}}})
        self.assertEqual(bundle.resolve(cfg)["choices"][0]["code"], "OM")
        self.assertEqual(bundle.resolve(bundle.load_config())["choices"][0]["code"], "SH")
        for bad in ({"funding": {"codex": "maybe"}}, {"funding": {"unknown": "reserve"}},
                    {"profiles": {}}, {"disabled_profiles": ["TYpo"]}, {"local": {"agy": "relative"}},
                    {"role_modes": {"balanced": {"Builder": ["OM", "GNH", "AX"]}}}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.load(bad)
        overlay = bundle.merge(self.load({}), {"disabled_profiles": ["OH"]})
        self.assertEqual(bundle.apply_preferences(overlay, {"disabled_profiles": ["OM", "OH"]})["disabled_profiles"], ["OH", "OM"])
        self.assertEqual(bundle.apply_preferences(overlay, {"disabled_profiles": []})["disabled_profiles"], ["OH"])
        cfg = self.load({"disabled_profiles": ["SH", "OM", "GNH"]})
        with self.assertRaisesRegex(ValueError, "No eligible"):
            bundle.resolve(cfg, job="Builder")
        with self.assertRaisesRegex(ValueError, "Disabled"):
            bundle.resolve(cfg, code="SH", role_override=True)

    def test_claude_56_routes_and_private_reserve(self):
        public = bundle.load_config()
        reserve = self.load({"funding": {"claude-code": "reserve"}})
        for mode, job, expected in [
            ("balanced", "Scout", ["GHM", "SL", "CSM"]),
            ("balanced", "Investigator", ["GNH", "SX", "OM"]),
            ("balanced", "Browser Operator", ["AL", "GNH", "OH"]),
            ("balanced", "Visual Critic", ["GNH", "AM", "OH"]),
            ("efficient", "Builder", ["SM", "CSM", "GHH"]),
            ("efficient", "Debugger", ["SM", "CSM", "GHH"]),
            ("balanced", "Builder", ["SH", "OM", "GNH"]),
            ("balanced", "Expert Builder", ["OM", "AM", "GNH"]),
            ("balanced", "Debugger", ["SX", "OM", "GNH"]),
            ("balanced", "Reviewer", ["SX", "OM", "GNH"]),
            ("balanced", "Architect", ["OH", "AH", "GNH"]),
            ("performance", "Builder", ["OH", "AH", "GNX"]),
            ("performance", "Expert Builder", ["OX", "AX", "GNX"]),
            ("performance", "Debugger", ["AH", "OH", "GNX"]),
            ("performance", "Reviewer", ["AH", "OH", "GNX"]),
            ("performance", "Architect", ["OX", "AX", "GNX"]),
            ("ui-pro", "UI Designer", ["OH", "GNH", "AH"]),
            ("ui-pro", "UI Builder", ["AM", "OM", "GNH"]),
            ("ui-pro", "Complex UI Builder", ["AH", "OX", "GNX"]),
            ("ui-pro", "Visual Critic", ["GNX", "OH", "AH"]),
        ]:
            for cfg in (public, reserve):
                choices = bundle.resolve(cfg, mode=mode, job=job)["choices"]
                order = expected if cfg is public else sorted(expected, key=lambda c: c.startswith(("O", "CS")))
                self.assertEqual([c["code"] for c in choices], order)
        exception, = bundle.resolve(public, mode="performance", job="Architect", code="FH")["choices"]
        self.assertTrue(exception["explicit_only"])

        for code in ("OMAX", "AMAX"):
            choice, = bundle.resolve(public, mode="performance", job="Architect", code=code)["choices"]
            self.assertTrue(choice["explicit_only"])

    def test_cross_provider_acceptance(self):
        cfg = bundle.load_config()
        for mode, author, reviewer in [("balanced", "codex", "OM"), ("balanced", "claude", "SX"),
                                       ("performance", "claude", "AH"), ("performance", "codex", "OH")]:
            choices = bundle.resolve(cfg, mode=mode, job="Reviewer", author_provider=author)["choices"]
            self.assertEqual(choices[0]["code"], reviewer)

    def test_balanced_escalation_is_job_specific(self):
        cfg = bundle.load_config()
        result = bundle.resolve(cfg, job="Expert Builder", code="AH")["choices"][0]
        self.assertTrue(result["explicit_only"])
        self.assertNotIn("explicit_only", bundle.resolve(cfg, job="Architect")["choices"][0])
        with self.assertRaisesRegex(ValueError, "outside"):
            bundle.resolve(cfg, job="Builder", code="AH")
        cfg["role_modes"]["balanced"]["Expert Builder"][0] = "AH"
        with self.assertRaisesRegex(ValueError, "Explicit exception"):
            bundle.validate(cfg)

    def test_exact_pins_exceptions_and_cross_provider_chains(self):
        cfg = bundle.load_config()
        for mode, jobs in cfg["role_modes"].items():
            for name, chain in jobs.items():
                row = bundle.resolve(cfg, mode=mode, job=name)["choices"]
                self.assertEqual([item["code"] for item in row], chain)
                self.assertEqual({item["provider"] for item in row}, {"claude", "gemini", "codex"})
        cfg["role_modes"]["balanced"]["Builder"][1] = "AH"
        with self.assertRaisesRegex(ValueError, "three different providers"):
            bundle.validate(cfg)

    def test_plugin_relay_depends_on_claude_and_local_recipe_stays_separate(self):
        cfg = self.load({"funding": {"claude-code": "disabled", "antigravity-claude": "reserve"}})
        self.assertEqual([e["code"] for e in bundle.resolve(cfg, design="claude-plugin")["choices"]], ["GNH"])
        self.assertEqual(bundle.resolve(cfg, code="AM")["choices"][0]["code"], "AM")
        cfg = self.load({"local": {"claude_mode": "orchestration"}})
        result = bundle.resolve(cfg, code="OM")
        with self.assertRaisesRegex(ValueError, "external Claude companion"):
            bundle.launch_plan(result, ".", "unused", "unused")
        self.assertIn("agent", bundle.resolve(cfg, code="OM", design="claude-plugin")["choices"][0])

    def test_plugin_does_not_accept_preferences_or_ship_a_private_file(self):
        cmd = [sys.executable, str(ROOT / "scripts/bundle.py"), "plugin", "--check", "--preferences",
               str(ROOT / "config/preferences.example.json")]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("bundled configuration only", proc.stderr)
        self.assertFalse((ROOT / "plugins/agent-orch/config/preferences.json").exists())

    def test_pinning_a_choice_preserves_the_selected_job(self):
        cfg = bundle.load_config()
        for mode in cfg["role_modes"]:
            for role in cfg["roles"]:
                if mode == "ui-pro" and role == "research":
                    continue
                for choice in bundle.resolve(cfg, mode=mode, role=role)["choices"]:
                    exact, = bundle.resolve(cfg, mode=mode, role=role, code=choice["code"])["choices"]
                    self.assertEqual(exact["job"], choice["job"])
                    if role == "qa":
                        self.assertIn("do not edit", exact["fit"])

    def test_disabled_nested_worker_and_relay_accounting(self):
        cfg = bundle.load_config(presets=["opus-haiku"])
        cfg["disabled_profiles"] = ["HM"]
        with self.assertRaisesRegex(ValueError, "Disabled orchestration worker"):
            bundle.resolve(cfg, mode="opus-haiku", code="OH", claude_mode="orchestration")
        cfg["funding"]["claude-code"] = "reserve"
        codex = bundle.resolve(cfg, design="claude-plugin")["choices"][0]
        self.assertEqual((codex["funding_route"], codex["relay_funding_preference"]), ("codex", "reserve"))

    def test_exceptions_name_jobs_and_slot_cannot_authorize_override(self):
        cfg = bundle.load_config()
        for mode, exceptions in cfg["role_exceptions"].items():
            text = (ROOT / f"skills/agent-orch-router/modes/{mode}.md").read_text()
            for exception in exceptions:
                self.assertIn(f"`{exception['profile']}` ({exception['job']} only)", text)
        with self.assertRaisesRegex(ValueError, "explicit profile"):
            bundle.resolve(cfg, mode="fleet", slot="browser", role="implementation", role_override=True)
        with self.assertRaisesRegex(ValueError, "role/lifecycle"):
            bundle.resolve(cfg, mode="efficient", code="TH", role="qa")
