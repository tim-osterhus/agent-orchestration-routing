"""Keep progressive routing documents aligned with executable contracts."""

from copy import deepcopy
import importlib.util
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/agent-orch-router"
SPEC = importlib.util.spec_from_file_location("router_bundle", ROOT / "scripts/bundle.py")
bundle = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(bundle)


def rows(source):
    return [[cell.strip() for cell in line.strip("|").split("|")]
            for line in source.splitlines()
            if line.startswith("| ") and not line.startswith("| ---")]


def documented_pool(source):
    pool = []
    flags = {"specialist": "specialist", "independent review": "independent_review",
             "escalation": "escalation", "one-off": "one_off_only",
             "ongoing thread": "ongoing_thread_only", "final review": "final_only",
             "verified adapter": "requires_verified_adapter", "explicit selection": "explicit_only"}
    for slot, exact, eligibility, task_fit in rows(source)[1:]:
        code = exact.split(": ", 1)[0]
        entry = {"slot": slot, "profile": code, "fit": task_fit}
        for part in eligibility.split("; "):
            if part in flags:
                entry[flags[part]] = True
            elif part.startswith("alternate for "):
                entry["fallback_for"] = part.removeprefix("alternate for ")
            elif part != "general":
                entry["roles"] = part.split(", ")
        if not task_fit.strip():
            raise AssertionError("Missing concrete task fit for " + code)
        pool.append(entry)
    return pool


class RouterDocumentTests(unittest.TestCase):
    def setUp(self):
        self.config = bundle.load_config()

    def documented_pools(self):
        pools = {}
        for path in (SKILL / "modes").glob("*.md"):
            blocks = re.findall(r"<!-- BEGIN GENERATED:pool:([^>]+) -->\n(.*?)<!-- END GENERATED:pool:\1 -->",
                                path.read_text(), re.S)
            self.assertTrue(blocks, path.name)
            for key, source in blocks:
                self.assertNotIn(key, pools, path.name)
                pools[key] = documented_pool(source)
        return pools

    def test_full_catalog_and_compact_index_preserve_every_exact_model_and_effort(self):
        catalog = {row[0]: (row[1], row[2]) for row in rows((SKILL / "references/catalog.md").read_text())
                   if row[0] in self.config["profiles"]}
        codes = sum((self.config["catalogs"][group] for group in ("frontier", "specialists", "general")), [])
        expected = {code: (self.config["profiles"][code]["model"],
                           self.config["profiles"][code]["effort"] or "unspecified") for code in codes}
        self.assertEqual(catalog, expected)
        efforts = {"l": "low", "m": "medium", "h": "high", "x": "xhigh",
                   "max": "max", "unspecified": "unspecified"}
        compact = {}
        models = {profile["model"] for profile in self.config["profiles"].values()}
        for row in rows((SKILL / "SKILL.md").read_text()):
            if len(row) != 2 or row[0] not in models or " → " not in row[1]:
                continue
            aliases, levels = row[1].split(" → ")
            aliases, levels = aliases.split("/"), levels.split("/")
            self.assertEqual(len(aliases), len(levels))
            for code, level in zip(aliases, levels):
                self.assertNotIn(code, compact)
                compact[code] = (row[0], efforts[level])
        with_preset = bundle.load_config(presets=["opus-haiku"])
        pooled = {e["profile"] for pool in bundle.mode_pools(with_preset).values() for e in pool}
        self.assertEqual(compact, {code: (bundle.profile(self.config, code)["model"],
                                          bundle.profile(self.config, code)["effort"]) for code in pooled})

    def test_selected_mode_pools_preserve_order_and_all_eligibility_fields(self):
        expected = {}
        for variant in self.config["variants"]:
            for mode, pool in bundle.mode_pools(self.config, variant).items():
                key = mode if mode in self.config["modes"] else f"{variant}/{mode}"
                expected[key] = pool
        self.assertEqual(self.documented_pools(), expected)

    def test_documented_fences_produce_identical_role_and_lifecycle_decisions(self):
        pools = self.documented_pools()
        for variant in self.config["variants"]:
            for mode in bundle.mode_pools(self.config, variant):
                key = mode if mode in self.config["modes"] else f"{variant}/{mode}"
                documented = deepcopy(self.config)
                pool = pools[key]
                documented["bindings"]["shared"][mode] = {e["slot"]: e["profile"] for e in pool}
                documented["modes"][mode] = [{k: v for k, v in e.items() if k != "profile"} for e in pool]
                for role in self.config["roles"]:
                    for kind in ("bounded", "controller"):
                        for bias in self.config["selection"]["bias_options"]:
                            kwargs = dict(variant=variant, mode=mode, role=role, assignment_kind=kind, bias=bias)
                            if mode in bundle.BURN_PROVIDERS:
                                kwargs.update(burn_account="authorized", burn_endpoint="queue end")
                            try:
                                expected = bundle.resolve(self.config, **kwargs)
                            except ValueError as error:
                                with self.assertRaisesRegex(ValueError, re.escape(str(error))):
                                    bundle.resolve(documented, **kwargs)
                            else:
                                self.assertEqual(bundle.resolve(documented, **kwargs), expected)

    def test_native_path_reaches_shared_dispatch_and_exactly_one_selected_mode(self):
        entrypoint = (SKILL / "SKILL.md").read_text()
        self.assertLessEqual(len(entrypoint.split()), 400)
        targets = re.findall(r"\[[^\]]*\]\((modes/[^)]+)\)", entrypoint)
        expected = {"modes/" + path.name for path in (SKILL / "modes").glob("*.md")}
        self.assertEqual(set(targets), expected)
        self.assertEqual(len(targets), len(expected))
        self.assertIn("](references/dispatch.md)", entrypoint)
        shared = (SKILL / "references/dispatch.md").read_text()
        self.assertIn("Use native workers", shared)
        self.assertIn("Native Codex workers remain leaves", shared)
        self.assertIn("Null/omitted caps", shared)
        self.assertIn("external-session cap does not gate uncapped native workers", shared)
        self.assertIn("Reviewers need reassignment to fix", shared)
        # Execution mechanics are authoritative in shared dispatch, not copied
        # into every mode. Mode-specific launch designs remain local.
        for target in targets:
            mode = (SKILL / target).read_text()
            if target == "modes/council-max.md":
                self.assertIn("](council.md)", mode)
                mode += (SKILL / "modes/council.md").read_text()
            # Count the complete required native read, not conditional provider references.
            budget = 2100 if target in {"modes/council.md", "modes/council-max.md", "modes/ui-pro.md"} else 1750
            self.assertLessEqual(len((entrypoint + shared + mode).split()), budget, target)
            self.assertIn("](../references/dispatch.md)", mode)
            self.assertNotRegex(mode, r"\]\([^)]*modes/|\]\([^)]*routing\.json|references/(execution|routing-policy)")
            self.assertNotIn("installed Claude Delegation skill", mode)

    def test_skill_markdown_links_resolve(self):
        for source in SKILL.rglob("*.md"):
            for target in re.findall(r"\[[^\]]*\]\(([^)]+)\)", source.read_text()):
                if "://" in target or target.startswith("#"):
                    continue
                self.assertTrue((source.parent / target.split("#", 1)[0]).is_file(),
                                f"{source.relative_to(SKILL)}: {target}")

    def test_coding_acceptance_is_conditional_and_complete_paths_remain_bounded(self):
        entrypoint = (SKILL / "SKILL.md").read_text()
        shared = (SKILL / "references/dispatch.md").read_text()
        acceptance = (SKILL / "references/coding-acceptance.md").read_text()
        self.assertNotIn("coding-acceptance.md", entrypoint)
        links = re.findall(r"\[[^\]]*\]\(([^)]+)\)", shared)
        self.assertEqual(links.count("coding-acceptance.md"), 1)
        for mode in (SKILL / "modes").glob("*.md"):
            with self.subTest(mode=mode.name):
                # Count the conditional document once, including when the mode
                # also links it. Ordinary research paths retain the old budgets.
                path = entrypoint + shared + mode.read_text() + acceptance
                if mode.name == "council-max.md":
                    path += (SKILL / "modes/council.md").read_text()
                budget = 2650 if mode.name in {"council.md", "council-max.md", "ui-pro.md"} else 2300
                self.assertLessEqual(len(path.split()), budget)

    def test_provider_defaults_and_mode_specific_controller_contracts_remain_distinct(self):
        shared = (SKILL / "references/dispatch.md").read_text()
        self.assertIn("](claude-execution.md)", shared)
        self.assertIn("](muse.md)", shared)
        claude = (SKILL / "references/claude-execution.md").read_text()
        self.assertIn("installed Claude Delegation skill", claude)
        self.assertIn("use the Implementation launch settings by default", claude)
        self.assertIn("An explicit Consultation uses its own controls", claude)
        self.assertIn("A review work order still does not authorize edits", claude)
        three_d = (SKILL / "modes/3d.md").read_text()
        self.assertIn("No controller model", three_d)
        self.assertNotIn("--design", three_d)
        for section, selector in (("Browser", "browser-3d"), ("Complex", "complex-3d")):
            self.assertIn(f"## {section}\n\nOffline selector: `--mode {selector}`.", three_d)
        research = (SKILL / "modes/frontier-research.md").read_text()
        self.assertIn("reviewer's blind failure modes before sharing any answers", research)
        self.assertIn("Two same-model runs do not establish model diversity", research)
        council = (SKILL / "modes/council.md").read_text()
        self.assertIn("every required member\'s evidence-backed endorsement of that same version", council)
        self.assertIn("Every material design change", council)
        ui = (SKILL / "modes/ui-pro.md").read_text()
        self.assertIn("identical final revision/build", ui)
        self.assertIn("same-build evidence", ui)

    def test_thorough_is_conditional_and_reviews_three_distinct_providers(self):
        entry = (SKILL / "SKILL.md").read_text()
        self.assertEqual(entry.count("references/thorough.md"), 1)
        self.assertIn("only for explicit", entry)
        text = (SKILL / "references/thorough.md").read_text()
        self.assertIn("provider distinct from the author and from the other reviewer", text)
        self.assertIn("same final candidate", text)
        self.assertNotIn("thorough", bundle.mode_pools(self.config))
        self.assertEqual(bundle.resolve(self.config, mode="balanced", role="qa", code="GNM")["choices"][0]["provider"],
                         "gemini")
        with self.assertRaisesRegex(ValueError, "role/lifecycle"):
            bundle.resolve(self.config, mode="balanced", role="qa", code="GNH")

    def test_fable_guidance_has_one_conditional_entrypoint_not_mode_preloads(self):
        target = "references/fable-prompting.md"
        shared = (SKILL / "references/dispatch.md").read_text()
        links = re.findall(r"\[[^\]]*\]\(([^)]+)\)", shared)
        self.assertEqual(links.count("fable-prompting.md"), 1)
        self.assertTrue((SKILL / target).is_file())
        # Conditional guidance must not become a required read for every mode worker.
        for mode in (SKILL / "modes").glob("*.md"):
            text = mode.read_text()
            for link in re.findall(r"\]\(([^)]*fable-prompting\.md[^)]*)\)", text):
                self.assertTrue(link.endswith("#automatic-usage-cap-fallback"), mode.name)
        fable_codes = {code for code, profile in self.config["profiles"].items()
                      if profile["model"] == "claude-fable-5-2"}
        link_paragraph = next(p for p in shared.splitlines() if "](fable-prompting.md)" in p)
        self.assertEqual(set(re.findall(r"\b(?:FM|FH|FX|FMAX)\b", link_paragraph)), fable_codes)

    def test_muse_checks_keep_permission_choice_separate_from_privacy(self):
        checks = (SKILL / "references/muse.md").read_text()
        self.assertIn("Honor explicit narrower profiles", checks)
        self.assertIn("Tool access does not expand work-order authority.", checks)
        self.assertIn("verify effective Contributor mode is off", checks)
        self.assertIn("Stop confidential work if effective data handling remains unknown.", checks)


if __name__ == "__main__":
    unittest.main()
