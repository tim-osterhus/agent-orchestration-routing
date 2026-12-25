#!/usr/bin/env python3
"""Inspect routing configuration and print launch plans. Never execute models."""

import argparse
from copy import deepcopy
from fnmatch import fnmatchcase
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import uuid

ROOT = Path(__file__).resolve().parents[1]
PLUGIN_DIR = ROOT / "plugins/agent-orch"
# Tracked sources copied into the generated Claude Code plugin; runtime/, hooks/ and .claude-plugin/ are maintained by hand.
PLUGIN_COPIES = ("skills/agent-orch-router", "docs", "scripts/bundle.py", "config", "LICENSE")
PLUGIN_GENERATED = PLUGIN_COPIES + ("agents",)
PLUGIN_PROVIDERS = {"codex", "claude"}
# Added only to the plugin's router copy; the canonical router stays host-neutral.
PLUGIN_POINTER = ("In Claude Code with the agent-orch plugin, use design `claude-plugin` and read "
                  "[Claude plugin dispatch](references/claude-plugin.md) before the first dispatch.\n\n")
REVIEW_ROLES = {"research", "planning", "qa", "spec-review"}
RELAY = {"model": "haiku", "effort": "low"}
EFFORTS = {"minimal", "low", "medium", "high", "xhigh", "max", "ultra"}
PERMISSION_MODES = {"default", "manual", "dontAsk", "auto", "acceptEdits", "plan", "bypassPermissions"}
RETIRED_PROFILES = {"LF": "LMAX", "L": "LMAX", "HK": "HM", "SF": "SM", "SMF": "SM", "SHF": "SH", "SXF": "SX",
                    "ALF": "AL", "AMF": "AM", "AHF": "AH", "AXF": "AX",
                    "AUF": "a verified current Astra profile", "CMAX": "CSX (XHigh) or CSMAX (Max)",
                    "SNH": "CSH", "CNH": "CSH", "SNX": "CSX", "SNMAX": "CSMAX"}
BURN_PROVIDERS = {"codex-burn": "codex", "claude-burn": "claude", "gemini-burn": "gemini"}
LIMIT_KEYS = ("max_parallel_workers", "max_external_sessions_per_assignment")


def check_mode(mode):
    require(mode not in {"hiq", "amusing", "balanced-split", "bulk"},
            f"Routing mode {mode} is retired. Select balanced or performance explicitly.")
    require(mode != "fast", "Routing mode fast is retired. Select efficient, performance, or balanced explicitly.")
    require(mode != "tokenburn", "Routing mode tokenburn is retired. Select a provider burn mode explicitly.")


def valid_tools(value):
    return value == "default" or isinstance(value, list) and all(isinstance(tool, str) and tool for tool in value)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def merge(base, patch):
    result = deepcopy(base)
    for key, value in patch.items():
        result[key] = merge(result[key], value) if isinstance(value, dict) and isinstance(result.get(key), dict) else deepcopy(value)
    return result


def profile(config, code, seen=None):
    seen = set() if seen is None else seen
    require(code not in RETIRED_PROFILES,
            f"Profile {code} is retired. Select {RETIRED_PROFILES.get(code)} explicitly and review its model, effort, and tier.")
    require(code in config["profiles"], f"Unknown profile: {code}")
    require(code not in seen, f"Alias cycle at {code}")
    item = config["profiles"][code]
    if "alias_of" in item:
        return profile(config, item["alias_of"], seen | {code})
    return deepcopy(item)


def is_disabled(config, code):
    """A disabled profile stays disabled under its aliases; disabling one alias leaves the others alone."""
    while code not in config["disabled_profiles"]:
        code = config["profiles"][code].get("alias_of")
        if code is None:
            return False
    return True


def job_pool(config, mode, assignments):
    entries = []
    for job, codes in assignments.items():
        require(job in config["jobs"], f"Unknown job: {job}")
        definition = config["jobs"][job]
        require(isinstance(codes, list) and len(codes) == 3 and
                {profile(config, code)["provider"] for code in codes} == {"codex", "gemini", "claude"},
                f"{mode}/{job} requires three different providers")
        for code in codes:
            item = profile(config, code)
            require(item.get("executable", True) and (item["provider"] != "gemini" or
                    item.get("access_mode") == "antigravity_subscription"), f"Unsupported job route: {code}")
            entries.append({"profile": code, "job": job, **definition})
    for exception in config.get("role_exceptions", {}).get(mode, []):
        job = exception["job"]
        require(job in assignments, f"Unavailable exception job: {job}")
        entries.append({"job": job, "roles": config["jobs"][job]["roles"], "explicit_only": True,
                        "specialist": True, **exception})
    return entries


def funding_route(item):
    provider = item["provider"]
    if provider == "claude":
        return "claude-code"
    if provider == "gemini" and item.get("access_mode") != "antigravity_subscription":
        return item["access_mode"]
    return provider


def apply_preferences(config, patch):
    """Personal preferences may reorder or disable candidates, never add capabilities."""
    require(isinstance(patch, dict) and set(patch) <= {"funding", "role_modes", "local", "disabled_profiles"},
            "Unknown preference key")
    for key in ("funding", "role_modes", "local"):
        require(isinstance(patch.get(key, {}), dict), f"Invalid {key} preferences")
    for mode, jobs in patch.get("role_modes", {}).items():
        require(mode in config["role_modes"] and isinstance(jobs, dict), f"Invalid mode override: {mode}")
        for job, codes in jobs.items():
            require(job in config["role_modes"][mode] and isinstance(codes, list) and
                    sorted(codes) == sorted(config["role_modes"][mode][job]), f"Only reorder {mode}/{job}")
    disabled = patch.get("disabled_profiles", [])
    require(isinstance(disabled, list), "Invalid disabled_profiles preferences")
    return {**merge(config, patch), "disabled_profiles": list(dict.fromkeys(config["disabled_profiles"] + disabled))}


def mode_pools(config, variant=None):
    variant = variant or config.get("default_variant")
    variants = config.get("variants", {})
    require(variant in variants if variants else variant is None, f"Unknown routing variant: {variant}")
    # Shared/custom top-level modes also preserve legacy mode overlays and presets.
    pools = {**variants.get(variant, {}).get("modes", {}), **config["modes"]}
    result = {}
    for mode, pool in pools.items():
        scope = "shared" if mode in config["modes"] else variant
        bindings = config.get("bindings", {}).get(scope, {}).get(mode, {})
        bound = []
        for source in pool:
            entry = deepcopy(source)
            if "slot" in entry:
                slot = entry["slot"]
                require(slot in config.get("slots", {}), f"Unknown slot: {slot}")
                require(slot in bindings, f"Missing binding for slot {slot} in {scope}/{mode}")
                require("profile" not in entry, f"Slot {slot} must use its binding, not a duplicate profile")
                entry["profile"] = bindings[slot]
            else:
                require("profile" in entry, f"Missing slot/profile in {mode}")
            bound.append(entry)
        result[mode] = bound
    for mode, jobs in config.get("role_modes", {}).items():
        require(mode not in result, f"Conflicting job and slot mode: {mode}")
        result[mode] = job_pool(config, mode, jobs)
    return result


def adapter_available(config, item):
    """Known adapter routes do not prove current account access or tool availability."""
    if item.get("executable", True) is False:
        return False
    if item["provider"] in {"codex", "claude"}:
        return True
    route = item["provider"]
    if item.get("access_mode"):
        # A known Muse Code route must never enable a different public API route.
        route += ":" + item["access_mode"]
    return config.get("adapters", {}).get(route, {}).get("verified", False) is True


def validate(config):
    require(config.get("schema_version") == 2, "Expected schema_version 2")
    require(set(config["funding"]) == {"codex", "gemini", "claude-code", "antigravity-claude"} and
            set(config["funding"].values()) <= {"preferred", "reserve", "disabled"},
            "Invalid funding routes or preferences")
    require(isinstance(config["disabled_profiles"], list), "disabled_profiles must be a list")
    for code in config["disabled_profiles"]:
        profile(config, code)
    local = config["local"]
    require(isinstance(local, dict) and set(local) <= {"claude_delegation", "claude_mode", "agy", "muse"},
            "Invalid local preference")
    for key, value in local.items():
        if key == "claude_mode":
            require(value in ("implementation", "orchestration", "consultation"), "Unknown local Claude mode")
        else:
            require(isinstance(value, str) and Path(value).is_absolute(), f"Expected absolute path for {key}")
    require(set(config["role_exceptions"]) <= set(config["role_modes"]), "Unknown exception mode")
    for mode, jobs in config["role_modes"].items():
        require(not set(jobs) - set(config["jobs"]), f"Unknown job in {mode}")
        for exception in config["role_exceptions"].get(mode, []):
            require(exception["job"] in jobs, f"Unknown exception job in {mode}")
            require(exception["profile"] not in jobs[exception["job"]],
                    "Explicit exception cannot enter its own automatic job")

    require(config["controller_design"] in config["designs"], "Unknown controller design")
    check_mode(config["default_mode"])
    require(config["default_mode"] in mode_pools(config), "Unknown default mode")
    require(config["execution_style"] in {"adaptive", "pure-orchestration", "supporting"}, "Invalid execution style")
    for key in LIMIT_KEYS:
        value = config.get(key)
        require(value is None or type(value) is int and value > 0, f"Invalid {key}")
    require(config["selection"]["bias"] in config["selection"]["bias_options"], "Invalid selection bias")
    for name, design in config["designs"].items():
        require(design["controller"] in {"codex", "claude"}, f"Invalid controller in {name}")
        require(design["native_workers"] == design["controller"], f"Native provider mismatch in {name}")
        require(design["external_workers"] in {"codex", "claude"} - {design["controller"]}, f"Invalid external provider in {name}")
        plugin = design.get("plugin_agents")
        require(plugin is None or design["controller"] == "claude" and isinstance(plugin, str) and plugin.replace("-", "").isalnum(),
                f"Plugin agents require a Claude controller and a simple plugin name in {name}")
    for code in config["profiles"]:
        item = profile(config, code)
        require(item["provider"] in {"codex", "claude", "muse", "gemini", "kimi", "deepseek", "glm"}, f"Unknown provider in {code}")
        documentary = item.get("executable", True) is False
        require(isinstance(item["model"], str) and item["model"].strip() or
                documentary and item["model"] is None and item.get("label"), f"Missing model in {code}")
        require(item["effort"] in EFFORTS or documentary and item["effort"] is None, f"Invalid effort in {code}")
        require(item["provider"] != "claude" or item["effort"] != "ultra", f"Claude does not use the Codex ultra effort in {code}")
        require("description" not in item or isinstance(item["description"], str) and item["description"].strip(), f"Invalid description in {code}")
        require(item.get("service_tier", "standard") == "standard", f"Only Standard service tier is supported in {code}")
        require(code != "CSX" or item["effort"] == "xhigh", "CSX retains Sonnet XHigh. Select CSMAX explicitly for Max.")
        target = item.get("context_target_tokens")
        require(target is None or type(target) is int and target > 0, f"Invalid context target in {code}")
    pools = []
    for name, variant in config.get("variants", {}).items():
        require(isinstance(variant.get("modes"), dict), f"Expected a mode pool mapping in variant {name}")
        require(not set(variant["modes"]) & set(BURN_PROVIDERS), "Burn pools must be shared top-level modes")
        require(config["default_mode"] in mode_pools(config, name), f"Unknown default mode in variant {name}")
        pools.extend(mode_pools(config, name).items())
    if not config.get("variants"):
        pools.extend(mode_pools(config).items())
    for scope, modes in config.get("bindings", {}).items():
        # Legacy complete configs can discard variants while retaining unused bindings.
        if scope != "shared" and not config.get("variants"):
            continue
        require(scope == "shared" or scope in config.get("variants", {}), f"Unknown binding scope: {scope}")
        source_modes = config["modes"] if scope == "shared" else config["variants"][scope]["modes"]
        for mode, bindings in modes.items():
            require(mode in source_modes, f"Unknown binding mode: {scope}/{mode}")
            for slot, code in bindings.items():
                require(slot in config.get("slots", {}), f"Unknown slot: {slot}")
                profile(config, code)
    catalogs = config.get("catalogs", {})
    catalog_codes = [code for codes in catalogs.values() for code in codes]
    require(len(set(catalog_codes)) == len(catalog_codes), "Catalogs must be disjoint")
    for code in catalog_codes:
        profile(config, code)
    for name, pool in pools:
        check_mode(name)
        require(isinstance(pool, list) and pool, f"Empty pool: {name}")
        identities = [(entry.get("job"), entry.get("slot", entry["profile"])) for entry in pool]
        require(len(set(identities)) == len(pool), f"Duplicate slot/profile identity in {name}")
        slots = {entry["slot"]: entry for entry in pool if "slot" in entry}
        for entry in pool:
            item = profile(config, entry["profile"])
            require(name not in BURN_PROVIDERS or item["provider"] == BURN_PROVIDERS[name],
                    f"{name} requires {BURN_PROVIDERS.get(name)} profiles only")
            require(set(entry.get("roles", config["roles"])) <= set(config["roles"]), f"Unknown role in {name}")
            for flag in ("one_off_only", "ongoing_thread_only", "final_only", "specialist", "independent_review", "escalation", "requires_verified_adapter", "explicit_only"):
                require(flag not in entry or type(entry[flag]) is bool, f"Invalid {flag} in {name}")
            if "fallback_for" in entry:
                target = entry["fallback_for"]
                require(isinstance(target, str), f"Invalid fallback seat in {name}")
                primary = slots.get(target)
                require(primary and primary is not entry and "fallback_for" not in primary, f"Invalid fallback seat in {name}")
                require(entry.get("final_only") and not entry.get("explicit_only")
                        and entry.get("roles")
                        and set(entry["roles"]) <= set(primary.get("roles", config["roles"])),
                        f"Invalid final fallback eligibility in {name}")
        fallbacks = [entry["fallback_for"] for entry in pool if "fallback_for" in entry]
        require(len(fallbacks) == len(set(fallbacks)), f"Multiple fallbacks for a seat in {name}")
    codex = config["codex"]
    require(all(value in {"read-only", "workspace-write", "danger-full-access"} for value in codex["sandbox_by_role"].values()), "Invalid Codex sandbox")
    require("default" in codex["sandbox_by_role"], "Missing default Codex sandbox")
    unknown = sorted(set(codex["sandbox_by_role"]) - set(config["roles"]) - {"default"})
    require(not unknown, f"Unknown role in sandbox_by_role: {unknown}")
    require(codex["approval_policy"] in {"never", "on-request", "on-failure", "untrusted"}, "Invalid Codex approval policy")
    require(type(codex["bypass_approvals_and_sandbox"]) is bool, "Invalid Codex bypass setting")
    require(codex["timeout_seconds"] is None or type(codex["timeout_seconds"]) is int and codex["timeout_seconds"] > 0, "Invalid Codex timeout")
    claude = config["claude"]
    require(profile(config, claude["default_profile"])["provider"] == "claude", "Claude default must be a Claude profile")
    require(claude["default_mode"] in claude["modes"], "Unknown Claude default mode")
    for name, mode in claude["modes"].items():
        require(name in {"consultation", "implementation", "orchestration"}, f"Unknown Claude mode: {name}")
        for field in ("timeout_seconds", "max_turns"):
            value = mode[field]
            require(value is None or type(value) is int and value > 0, f"Invalid {field} for {name}")
        idle = mode.get("idle_timeout_seconds")
        require(idle is None or type(idle) is int and idle > 0, f"Invalid idle_timeout_seconds for {name}")
        require(mode["permission_mode"] in PERMISSION_MODES, f"Invalid permissions for {name}")
        require(mode["permission_prompts"] in {"none", "host"}, f"Invalid prompt handling for {name}")
        require(valid_tools(mode["tools"]), f"Invalid tool list for {name}")
        for field in ("allowed_tools", "disallowed_tools"):
            require(isinstance(mode[field], list) and all(isinstance(rule, str) and rule for rule in mode[field]), f"Invalid {field} for {name}")
        for field in ("restricted", "suppress_mcp", "no_chrome"):
            require(type(mode[field]) is bool, f"Invalid {field} for {name}")
        lean = mode.get("lean_jobs", [])
        require(isinstance(lean, list) and all(job in config["jobs"] for job in lean), f"Invalid lean_jobs for {name}")
        require(not (mode["restricted"] and mode["permission_mode"] == "bypassPermissions"), "Claude restricted mode is incompatible with bypassPermissions")
        if name == "consultation":
            reviewer = mode["reviewer"]
            require(type(reviewer["enabled"]) is bool and valid_tools(reviewer["tools"]), "Invalid reviewer configuration")
            require(reviewer["permission_mode"] in PERMISSION_MODES and reviewer["model"], "Invalid reviewer mode/model")
            require(isinstance(reviewer.get("prompt"), str) and reviewer["prompt"].strip(), "Missing reviewer prompt")
        if name == "orchestration":
            require(type(mode.get("enabled")) is bool, "Invalid orchestration enablement")
            if not mode["enabled"] or not {"worker", "controller_profiles", "nested_delegation"}.intersection(mode):
                continue
            require(mode.get("controller_profiles"), "Missing orchestration controllers")
            require(isinstance(mode.get("worker"), dict), "Missing orchestration worker")
            worker = mode["worker"]
            require(worker["effort"] in EFFORTS - {"ultra"} and worker["model"], "Invalid orchestration worker")
            require(valid_tools(worker["tools"]), "Invalid orchestration worker tools")
            require(type(mode.get("nested_delegation")) is bool, "Invalid nested-delegation setting")
            for code in mode["controller_profiles"]:
                require(profile(config, code)["provider"] == "claude", "Orchestration controller must be Claude")
    return config


def load_config(path=None, presets=(), overlays=(), root=None, validate_config=True, preferences=None):
    root = Path(root) if root is not None else ROOT
    with open(path or root / "config/routing.json", encoding="utf-8") as handle:
        config = json.load(handle)
    if config.pop("registry", False):
        folder = Path(path).parent if path else root / "config"
        for filename in ("models.json", "roles.json", "preferences.example.json"):
            config = merge(config, json.loads((folder / filename).read_text(encoding="utf-8")))
    for name in presets:
        require(name and name.replace("-", "").isalnum(), "Preset names must be simple names")
        with open(root / "config/presets" / (name + ".json"), encoding="utf-8") as handle:
            config = merge(config, json.load(handle))
    for path in overlays:
        with open(path, encoding="utf-8") as handle:
            config = merge(config, json.load(handle))
    if preferences is not None:
        config = apply_preferences(config, json.loads(Path(preferences).read_text(encoding="utf-8")))
    return validate(config) if validate_config else config


def eligible(entry, role, assignment_kind, ongoing, final):
    return (role in entry.get("roles", [role])
            and not (entry.get("one_off_only") and assignment_kind != "bounded")
            and not (entry.get("ongoing_thread_only") and not ongoing)
            and not (entry.get("final_only") and not final))


def resolve(config, *, mode=None, code=None, slot=None, role=None, design=None, job=None, author_provider=None,
            assignment_kind="bounded", ongoing=False, final=False,
            allow_out_of_pool=False, role_override=False, claude_mode=None,
            burn_account=None, burn_endpoint=None, variant=None, bias=None):
    explicit_mode = mode is not None
    mode = mode or config["default_mode"]
    check_mode(mode)
    design = design or config["controller_design"]
    variant = variant or config.get("default_variant")
    pools = mode_pools(config, variant)
    bias = bias or config["selection"]["bias"]
    require(bias in config["selection"]["bias_options"], "Invalid selection bias")
    require(mode in pools, f"Unknown routing mode: {mode}")
    require(design in config["designs"], f"Unknown controller design: {design}")
    role = role or (config["jobs"][job]["roles"][0] if job in config["jobs"] else "implementation")
    require(role in config["roles"], f"Unknown task role: {role}")
    require(assignment_kind in {"bounded", "controller"}, "Invalid assignment kind")
    require(not final or role in {"qa", "spec-review"}, "Final review must have a review role")
    burn_provider = BURN_PROVIDERS.get(mode)
    if burn_provider:
        require(explicit_mode, "Burn modes require explicit invocation with --mode")
        require(isinstance(burn_account, str) and burn_account.strip(), "Burn modes require an identified --burn-account")
        require(isinstance(burn_endpoint, str) and burn_endpoint.strip(), "Burn modes require an identified reset/deadline or queue endpoint with --burn-endpoint")
    else:
        require(burn_account is None and burn_endpoint is None, "Burn account and endpoint apply only to burn modes")
    pool = pools[mode]
    require(not (code and slot), "Select a slot or exact profile, not both")
    require(not role_override or code, "Role override requires an explicit profile")
    if job:
        require(not slot and mode in config["role_modes"] and job in config["role_modes"][mode],
                f"Unknown or incompatible job: {job}")
        pool = [e for e in pool if e["job"] == job]
        require(not allow_out_of_pool and not role_override, "A named job cannot override its pool or role")
    if author_provider:
        require(author_provider in {"codex", "gemini", "claude"} and role in {"qa", "spec-review"}
                and mode in config["role_modes"], "Author preference applies to review jobs only")
    plugin = config["designs"][design].get("plugin_agents")
    def status(code):
        item = profile(config, code)
        if is_disabled(config, code) or (plugin and item["provider"] == "codex"
                and config["funding"]["claude-code"] == "disabled"):
            return "disabled"
        return config["funding"].get(funding_route(item), "preferred")
    # Apply the same job preference before exact pins and automatic choices.
    if mode in config["role_modes"] and not job:
        default = {"planning": "Architect", "research": "Investigator", "qa": "Reviewer",
                   "spec-review": "Reviewer", "frontend": "UI Builder"}.get(role)
        if mode == "ui-pro" and role in {"qa", "spec-review"}:
            default = "Technical Reviewer"
        pool.sort(key=lambda e: e["job"] != default)
    unavailable = []
    if slot:
        require(mode not in config["role_modes"], f"Unknown slot: {slot}. Use --job with {mode} in v0.2.0.")
        require(slot in config.get("slots", {}), f"Unknown slot: {slot}")
        selected = [entry for entry in pool if entry.get("slot") == slot]
        require(selected, f"Slot {slot} is outside the active pool")
        require(eligible(selected[0], role, assignment_kind, ongoing, final),
                "Slot violates role/lifecycle restrictions; an authorized override requires --profile instead of --slot, plus --role-override")
    elif code:
        requested = profile(config, code)
        matches = [entry for entry in pool if profile(config, entry["profile"]) == requested]
        require(matches or allow_out_of_pool, "Profile is outside the active pool; explicit out-of-pool authorization is required")
        require(matches or role_override, "Out-of-pool profile has no role/lifecycle eligibility in the active pool. Explicit --role-override required.")
        require(role_override or any(eligible(entry, role, assignment_kind, ongoing, final) for entry in matches), "Profile violates role/lifecycle restrictions; explicit override required")
        allowed = [entry for entry in matches if eligible(entry, role, assignment_kind, ongoing, final)]
        allowed = allowed or (matches if role_override else [])
        # An exact profile request stays exact even if its aliases or slot bindings change.
        # A profile request needs one exact launch target, not duplicate model launches.
        # Take the first eligible job only. Never merge flags from other slots.
        selected = [{**allowed[0], "profile": code}] if allowed else [{"profile": code}]
    else:
        by_slot = {entry["slot"]: entry for entry in pool if "slot" in entry}
        candidates = [entry for entry in pool
                      if not entry.get("explicit_only") and eligible(entry, role, assignment_kind, ongoing, final)
                      and ("fallback_for" not in entry
                           or not adapter_available(config, profile(config, by_slot[entry["fallback_for"]]["profile"])))]
        if mode in config["role_modes"]:
            # A transport role can match several jobs. Never borrow a different job's fallbacks.
            if candidates:
                chosen = candidates[0]["job"]
                candidates = [e for e in candidates if e["job"] == chosen]
        unavailable = [e["profile"] for e in candidates if status(e["profile"]) == "disabled"
                       or not adapter_available(config, profile(config, e["profile"]))]
        candidates = [e for e in candidates if e["profile"] not in unavailable]
        if mode in config["role_modes"]:
            candidates.sort(key=lambda e: (profile(config, e["profile"])["provider"] == author_provider,
                                           status(e["profile"]) == "reserve"))
        specialists = [entry for entry in candidates if entry.get("specialist")]
        selected = specialists or candidates
    require(selected, "No eligible profile with a verified adapter; do not substitute silently")
    choices = []
    for entry in selected:
        candidate = entry["profile"]
        require(status(candidate) != "disabled", f"Disabled profile or funding route: {candidate}")
        item = profile(config, candidate)
        # A plugin design dispatches every Codex and Claude profile through its pinned host agent.
        plugin_route = bool(plugin) and item["provider"] in PLUGIN_PROVIDERS and item.get("executable", True)
        native = plugin_route or item["provider"] == config["designs"][design]["controller"]
        choice = {"code": candidate, **item, "dispatch": ("native-" if native else "external-") + item["provider"]}
        choice["funding_route"] = funding_route(item)
        choice["funding_preference"] = status(candidate)
        # A role override can match an entry whose job does different work; do not label or configure it as that job.
        if "job" in entry and role in config["jobs"][entry["job"]]["roles"]:
            choice["job"] = entry["job"]
            choice["fit"] = entry["fit"]
        if "slot" in entry:
            choice["slot"] = entry["slot"]
        if "fallback_for" in entry:
            choice["fallback_for"] = entry["fallback_for"]
        if plugin_route:
            if item["provider"] == "codex":
                codex_plugin_sandboxes(config)
                choice["relay_funding_route"] = "claude-code"
                choice["relay_funding_preference"] = config["funding"]["claude-code"]
            choice["agent"] = plugin + ":" + agent_name(candidate, item)
        for flag in ("specialist", "independent_review", "escalation", "explicit_only"):
            if entry.get(flag):
                choice[flag] = True
        if item["provider"] == "claude" and not native and not claude_mode and config["local"].get("claude_mode"):
            choice["claude_mode"] = config["local"]["claude_mode"]
            choice["execution"] = {"external_companion": True, "launch_plan_supported": False}
        elif item["provider"] == "claude":
            selected_mode = claude_mode or "implementation"
            require(selected_mode in config["claude"]["modes"], "Unknown Claude mode")
            settings = deepcopy(config["claude"]["modes"][selected_mode])
            if selected_mode == "orchestration":
                require(settings.get("enabled"), "Orchestration is disabled by configuration")
            if selected_mode == "orchestration" and "worker" in settings:
                require(candidate in settings["controller_profiles"], "Profile cannot control this orchestration preset")
                worker = settings["worker"]
                for disabled in config["disabled_profiles"]:
                    target = profile(config, disabled)
                    require((worker["model"], worker["effort"]) != (target["model"], target["effort"]),
                            f"Disabled orchestration worker: {disabled}")
            choice.update(claude_mode=selected_mode, execution=settings)
            if plugin_route:
                choice["permission_mode_inherited"] = True
        elif item["provider"] == "codex":
            choice["execution"] = deepcopy(config["codex"])
        else:
            choice["execution"] = {"launch_plan_supported": False, "adapter_required": True,
                                   "adapter_route_available": adapter_available(config, item),
                                   "account_access_verified": False,
                                   "notice": "Requires a separately verified provider adapter and exact account access. No bundled launcher or substitution."}
        choices.append(choice)
    result = {"controller_design": design, "controller": config["designs"][design]["controller"],
            "routing_variant": variant, "routing_mode": mode, "role": role, "selection_bias": bias,
            "execution_style": config["execution_style"], "choices": choices,
            "overrides": {"out_of_pool": allow_out_of_pool, "role_or_lifecycle": role_override},
            "limits": {key: config.get(key) for key in LIMIT_KEYS},
            "notice": "Eligibility only, not measured suitability, account access, or dispatch verification."}
    if unavailable:
        result["unavailable_profiles"] = unavailable
    if burn_provider:
        result["burn"] = {"provider": burn_provider, "account": burn_account, "endpoint": burn_endpoint}
        if any(choice["provider"] != burn_provider for choice in choices):
            result["burn"]["out_of_provider_exception"] = True
            result["notice"] += " Explicit cross-provider exception. The selected burn account does not apply to this worker."
    return result


class ClaudeIdleTimer:
    """Caller-side timer for a streamed plan. Never starts or stops a process."""

    def __init__(self, seconds):
        self.seconds = seconds
        self.last_activity = time.monotonic()

    def remaining(self):
        remaining = self.seconds - (time.monotonic() - self.last_activity)
        if remaining <= 0:
            raise TimeoutError("Claude idle timeout")
        return remaining

    def progress(self):
        """Also usable for independently verified progress of an owned tool."""
        self.remaining()  # Late activity cannot revive an expired run.
        self.last_activity = time.monotonic()

    def observe(self, event):
        self.remaining()
        kind = event.get("type")
        if kind == "stream_event":
            partial = event["event"]
            if partial["type"] in {"content_block_start", "content_block_delta"}:
                self.progress()
        elif kind == "assistant" and not event.get("error") and event["message"].get("content"):
            self.progress()
        elif kind == "user" and any(isinstance(block, dict) and block.get("type") == "tool_result"
                                    for block in event["message"].get("content", [])):
            self.progress()


def launch_plan(resolved, cwd, prompt_file, artifacts, resume=None, lean=None):
    require(len(resolved["choices"]) == 1, "Select one explicit --profile for a launch plan")
    choice = resolved["choices"][0]
    require(not choice["execution"].get("external_companion"), "Use the configured external Claude companion recipe")
    require(choice.get("executable", True), "Documentary catalog record has no verified executable configuration")
    require(choice["provider"] in {"codex", "claude"},
            f"No bundled launch adapter for provider {choice['provider']}; use a separately verified provider adapter")
    require(choice["dispatch"].startswith("external-"), "Native routes require the host's worker controls, not an external CLI launch plan")
    cwd, prompt_file, artifacts = (str(Path(path).expanduser().resolve()) for path in (cwd, prompt_file, artifacts))
    require(Path(cwd).is_dir(), "cwd must be an existing directory")
    require(Path(prompt_file).is_file(), "prompt file must exist")
    if resume is not None:  # An empty value is a lost session ID, not a request for a new session.
        uuid.UUID(resume)
    plan = {"executes": False, "profile": choice, "cwd": cwd, "stdin_file": prompt_file,
            "stdout_file": str(Path(artifacts) / "result.json"), "stderr_file": str(Path(artifacts) / "stderr.log"),
            "required_checks": ["signed-in subscription route", "exact returned model", "requested effort versus effective effort", "exit status and complete result", "owned-process lifecycle"],
            "environment_unset": [], "timeout_seconds": None}
    if "burn" in resolved:
        plan["burn"] = deepcopy(resolved["burn"])
        plan["required_checks"].append("explicit burn authorization, identified provider account and endpoint, authorized queue, and prior mode")
        if resolved["burn"].get("out_of_provider_exception"):
            plan["required_checks"].append("explicit cross-provider exception uses a separate account route, not the selected burn account")
    if choice["provider"] == "codex":
        require(resume is None, "Codex resume planning is not implemented; use the documented exact-session CLI route")
        require(choice.get("service_tier", "standard") == "standard", "Only Standard service tier is supported")
        settings = choice["execution"]
        sandbox = settings["sandbox_by_role"].get(resolved["role"], settings["sandbox_by_role"]["default"])
        args = ["codex", "exec", "--model", choice["model"], "-c", "model_reasoning_effort=" + json.dumps(choice["effort"]),
                "--cd", cwd, "--json"]
        if settings["bypass_approvals_and_sandbox"]:
            args += ["--dangerously-bypass-approvals-and-sandbox"]
            plan["required_checks"].append("explicit user authorization for approval and sandbox bypass")
        else:
            args += ["--sandbox", sandbox, "-c", "approval_policy=" + json.dumps(settings["approval_policy"])]
            if sandbox == "danger-full-access":
                plan["required_checks"].append("trusted workspace and assignment-scoped full-access settings")
        args += ["-"]
        plan["timeout_seconds"] = settings["timeout_seconds"]
        plan["stdout_file"] = str(Path(artifacts) / "events.jsonl")
        plan["required_checks"] += ["Standard service tier on the actual route", "configured approval policy supported by unattended route", "sandbox does not constrain connector side effects", "no recursive controller launches", "caller-supplied deadline if required"]
    else:
        settings = choice["execution"]
        plan["timeout_seconds"] = settings["timeout_seconds"]
        plan["environment_unset"] = ["CLAUDE_CODE_EFFORT_LEVEL", "CLAUDE_CODE_SKIP_PROMPT_HISTORY"]
        args = ["claude", "-p", "--model", choice["model"], "--effort", choice["effort"]]
        args += ["--resume", resume] if resume else ["--session-id", str(uuid.uuid4())]
        if settings["max_turns"] is not None:
            args += ["--max-turns", str(settings["max_turns"])]
        if settings["restricted"]:
            args += ["--restricted", "--setting-sources", "", "--disable-slash-commands", "--settings", '{"autoMemoryEnabled":false}']
        # Skill, MCP and browser listings are re-sent on every request, used or not.
        require(lean is not False or not (settings["restricted"] or settings["suppress_mcp"] or settings["no_chrome"]),
                f"--no-lean cannot load what the {choice['claude_mode']} settings suppress; change them in an overlay")
        if lean is None:
            lean = choice.get("job") in settings.get("lean_jobs", [])
        if lean and not settings["restricted"]:
            args += ["--disable-slash-commands"]
        if lean:
            plan["required_checks"].append("packet needs no skill, MCP server or browser; otherwise plan with --no-lean")
        if settings["suppress_mcp"] or lean:
            args += ["--strict-mcp-config", "--mcp-config", '{"mcpServers":{}}']
        if settings["no_chrome"] or lean:
            args += ["--no-chrome"]
        if choice["claude_mode"] == "consultation":
            tools = settings["tools"]
            reviewer = settings["reviewer"]
            if reviewer["enabled"]:
                definitions = {"consultation-controller": {"description": "Consultation controller", "prompt": "",
                    "permissionMode": settings["permission_mode"]},
                    "review-worker": {"description": "Bounded independent review", "prompt": reviewer["prompt"],
                    "model": reviewer["model"], "permissionMode": reviewer["permission_mode"], "omitClaudeMd": True}}
                if tools != "default":
                    definitions["consultation-controller"]["tools"] = tools + ["Agent(review-worker)"]
                if reviewer["tools"] != "default":
                    definitions["review-worker"]["tools"] = reviewer["tools"]
                if settings["max_turns"] is not None:
                    definitions["review-worker"]["maxTurns"] = settings["max_turns"]
                args += ["--agents", json.dumps(definitions), "--agent", "consultation-controller",
                         "--tools", "default" if tools == "default" else ",".join(tools + ["Agent"])]
            else:
                args += ["--tools", "default" if tools == "default" else ",".join(tools)]
        else:
            args += ["--tools", "default" if settings["tools"] == "default" else ",".join(settings["tools"])]
            if choice["claude_mode"] == "orchestration" and "worker" in settings:
                worker = settings["worker"]
                definition = {"description": "Bounded orchestration worker", "prompt": "Complete the assigned work and checks. Preserve ownership. Return evidence. Escalate very complex work to the controller. Share a supplied deadline; otherwise no default timeout applies. Stop on cancellation.",
                              "model": worker["model"], "effort": worker["effort"]}
                if worker["tools"] != "default":
                    definition["tools"] = worker["tools"]
                if not settings["nested_delegation"]:
                    definition["disallowedTools"] = ["Agent"]
                if settings["max_turns"] is not None:
                    definition["maxTurns"] = settings["max_turns"]
                args += ["--agents", json.dumps({"haiku-worker": definition})]
            if choice["claude_mode"] == "orchestration":
                policy = ("Delegate basic and parallelizable work to haiku-worker at the configured model/effort. The Opus controller retains very complex work and integration."
                          if "worker" in settings else
                          "Work directly or use native Claude subagents at your discretion. Choose eligible models and efforts for the work. Honor exact pins and disabled profiles.")
                plan["work_order_requirement"] = (
                    policy + " Pass inherited mode/pool/role, scope, ownership, permissions, tools, context isolation, "
                    "neutral-review requirements, remaining deadlines, assignment-wide limits, and allocated delegation capacity to descendants. "
                    "Under positive caps, use only parent-allocated remaining worker/external-session capacity; without allocation, return a capacity request instead of launching helpers. "
                    "Null/omitted caps impose no allocation gate or quota. Helpers add no votes.")
                plan["required_checks"] += ["explicit user authorization for orchestration", "worker model and effort if delegated"]
        if settings["permission_mode"] == "bypassPermissions":
            args += ["--dangerously-skip-permissions"]
            plan["required_checks"].append(
                "trusted workspace and assignment-scoped full-access settings" if choice["claude_mode"] == "implementation"
                else "explicit assignment-level permission-bypass authorization")
        else:
            args += ["--permission-mode", settings["permission_mode"]]
        if settings["allowed_tools"]:
            args += ["--allowedTools", *settings["allowed_tools"]]
        if settings["disallowed_tools"]:
            args += ["--disallowedTools", *settings["disallowed_tools"]]
        args += ["--permission-prompts", settings["permission_prompts"]]
        plan["idle_timeout_seconds"] = settings.get("idle_timeout_seconds")
        if plan["idle_timeout_seconds"] is not None:
            args += ["--output-format", "stream-json", "--verbose", "--include-partial-messages", "--forward-subagent-text"]
            plan["result_file"] = plan["stdout_file"]
            plan["stdout_file"] = str(Path(artifacts) / "events.jsonl")
            plan["required_checks"] += ["enforce idle_timeout_seconds on meaningful progress, not keepalives",
                                        "save the terminal result event to result_file and verify session and exit status"]
        else:
            args += ["--output-format", "json"]
        if settings["permission_prompts"] == "host":
            plan["required_checks"].append("configured host permission responder is available")
        if settings["permission_mode"] in {"auto", "acceptEdits", "bypassPermissions"}:
            plan["required_checks"].append("native child permission modes may be overridden by parent inheritance")
        if choice.get("context_target_tokens"):
            plan["required_checks"].append("context target is soft unless independently enforced")
    plan["argv"] = args
    return plan


def agent_name(code, item):
    return item["provider"] + "-" + code.lower()


def codex_plugin_sandboxes(config):
    """Sandbox requests for unattended relay threads."""
    codex = config["codex"]
    require(not codex["bypass_approvals_and_sandbox"] and codex["approval_policy"] == "never",
            "Codex plugin agents run unattended app-server threads: approval_policy must be never and bypass disabled")
    return {role: codex["sandbox_by_role"].get(role, codex["sandbox_by_role"]["default"]) for role in config["roles"]}


def frontmatter(fields):
    return "---\n" + "".join(f"{key}: {value}\n" for key, value in fields.items()) + "---\n"


def codex_agent(config, code, item):
    sandboxes = codex_plugin_sandboxes(config)
    role_controls = "; ".join(
        f'{", ".join(roles)}: {directive}'
        for sandbox, directive in (("read-only", "no sandbox flag"), ("workspace-write", "add `--write`"),
                                   ("danger-full-access", "add `--full-access`"))
        if (roles := [role for role, value in sandboxes.items() if value == sandbox]))
    summary = f"profile {code} (Codex {item['model']}, {item['effort']})"
    return frontmatter({
        "name": agent_name(code, item),
        "description": f"Router-only relay for {summary}. Dispatch only when agent-orch-router selects {code}.",
        "model": RELAY["model"], "effort": RELAY["effort"], "tools": "Bash"}) + f"""
You relay one agent-orch-router work order to {summary}. You are a forwarder, not a worker.

Your prompt has a `Role:` line, an optional `Access:` line, a `Work order file:` line with an absolute path, and optionally a `Resume thread:` line.

1. Use the sandbox flag for the role: {role_controls}. An explicit Access may only narrow that setting: `read-only` omits both flags, `workspace-write` adds `--write`, `full-access` adds `--full-access`. Reject unknown, duplicate or wider controls. Never combine flags. If the role is missing or not listed, return `RELAY ERROR: missing or unknown Role` and run nothing.
2. Use the work order file only if its path is absolute and contains no double quote, backtick, dollar sign, or line break. Otherwise return `RELAY ERROR: unusable Work order file` and run nothing.
3. If there is a `Resume thread:` id, add `--resume-thread <id>`. Use it only if it contains just letters, digits, hyphens, and underscores. Otherwise return `RELAY ERROR: unusable Resume thread` and run nothing.
4. Run this single-line Bash command in the foreground with the default Bash timeout. Do not run it in the background:

```bash
node "${{CLAUDE_PLUGIN_ROOT}}/runtime/codex/scripts/codex-companion.mjs" task --json --detach --model {item['model']} --effort {item['effort']} [--write|--full-access] [--resume-thread <id>] --prompt-file "<work order file>"
```

5. Each run returns within about 100 seconds, sooner when Codex reports new activity. While its stdout is a JSON object with `"status": "running"`, Codex is still working: run the identical command again, unchanged, and set that Bash call's description to the JSON's `description` value, copied exactly. Do not reply in between. Repeating the command waits on the same Codex run; it never starts a second one.
6. Once stdout shows any other status, the run is over. If the command succeeded, your entire reply is its stdout, character for character: the JSON object from its first `{{` to its last `}}`. Start your reply with `{{`. The controller parses it. Do not summarize, reformat, shorten, label, or fence it, and add nothing before or after it, not even a status line. If the command failed, reply with only its exit status and stderr.

Do not read or edit files, inspect the repository, retry a failed command, change the model, effort, or sandbox, or add commentary.
"""


def claude_agent(config, code, item):
    fields = {"name": agent_name(code, item),
              "description": f"Router-only worker for profile {code} ({item['model']}, {item['effort']}). Dispatch only when agent-orch-router selects {code}.",
              "model": item["model"], "effort": item["effort"]}
    target = item.get("context_target_tokens")
    if target:
        require(100000 <= target <= 1000000, f"Context target for {code} is outside the supported auto-compact window")
        fields["autoCompactWindow"] = target  # A compaction threshold, still a soft context target.
    return frontmatter(fields) + f"""
You are an agent-orch-router worker for profile {code}: `{item['model']}` at effort `{item['effort']}`. Complete only the attached work order.

- Change only files matching its `Write:` list. Treat `Forbidden:` paths and changes that existed before you started as read-only.
- If the work needs a change outside your `Write:` list, stop and return a handoff request naming the file, the change, and the reason. Do not make the change.
- Roles {", ".join(role for role in config["roles"] if role in REVIEW_ROLES)} are non-writing assignments. Never edit in a review role.
- Run the listed acceptance checks. Return changed files, checks with results, findings, handoff requests, and anything unverified.
- Claude helpers may delegate within inherited variant, mode, pool, role, scope, ownership, permissions, tools, context isolation, and remaining limits/deadlines. Pass these fences to descendants. Review helpers receive neutral packets and add no votes. Under positive assignment-wide concurrency caps, use only coordinator-allocated remaining capacity; without an allocation, return a capacity request instead of launching helpers. Null/omitted caps add no quota or allocation gate. Do not start nested Codex controllers or another top-level coordinator.
"""


# `git rev-parse --local-env-vars`. Git hooks and `git rebase --exec` export these; inherited, they
# override `git -C <cwd>` and point reads and writes at the caller's repository instead.
GIT_LOCAL_ENV = frozenset((
    "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_CONFIG", "GIT_CONFIG_PARAMETERS", "GIT_CONFIG_COUNT",
    "GIT_OBJECT_DIRECTORY", "GIT_DIR", "GIT_WORK_TREE", "GIT_IMPLICIT_WORK_TREE", "GIT_GRAFT_FILE",
    "GIT_INDEX_FILE", "GIT_NO_REPLACE_OBJECTS", "GIT_REPLACE_REF_BASE", "GIT_PREFIX",
    "GIT_INTERNAL_SUPER_PREFIX", "GIT_SHALLOW_FILE", "GIT_COMMON_DIR"))


def git_env():
    return {key: value for key, value in os.environ.items() if key not in GIT_LOCAL_ENV}


def git_lines(cwd, *args):
    result = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, env=git_env())
    require(result.returncode == 0, f"git {args[0]} failed in {cwd}: {result.stderr.decode(errors='replace').strip()}")
    return [entry.decode() for entry in result.stdout.split(b"\0") if entry]


def source_files(prefix):
    """Tracked and untracked-but-not-ignored files, so ignored local material never enters the plugin."""
    return git_lines(ROOT, "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", prefix)


def plugin_files(config):
    require((ROOT / ".claude-plugin/marketplace.json").is_file(), "Run plugin generation from the repository checkout")
    files = {}
    for prefix in PLUGIN_COPIES:
        for rel in source_files(prefix):
            if not (ROOT / rel).is_file():
                continue
            data = (ROOT / rel).read_bytes()
            if rel == "skills/agent-orch-router/SKILL.md":
                head, separator, body = data.decode().partition("\n---\n")
                require(separator and head.startswith("---\n") and "disable-model-invocation" not in head, "Unexpected router frontmatter")
                require(body.count("\nOptional: ") == 1, "Router copy needs one Optional paragraph for the plugin pointer")
                # Host-specific installed copy: Claude Code may not invoke the router implicitly.
                body = body.replace("\nOptional: ", "\n" + PLUGIN_POINTER + "Optional: ")
                data = (head + "\ndisable-model-invocation: true" + separator + body).encode()
            files[rel] = data
    for code in config["profiles"]:
        item = profile(config, code)
        if not item.get("executable", True):
            continue  # Documentary catalog records have no verified model or effort to pin.
        if item["provider"] == "codex":
            files[f"agents/{agent_name(code, item)}.md"] = codex_agent(config, code, item).encode()
        elif item["provider"] == "claude":
            files[f"agents/{agent_name(code, item)}.md"] = claude_agent(config, code, item).encode()
    return files


def sync_plugin(config, check):
    expected = plugin_files(config)
    actual = {}
    for top in PLUGIN_GENERATED:
        path = PLUGIN_DIR / top
        candidates = [path] if path.is_file() else path.rglob("*") if path.is_dir() else []
        for item in candidates:
            if item.is_file() and not {"__pycache__", ".DS_Store"} & set(item.parts):
                actual[item.relative_to(PLUGIN_DIR).as_posix()] = item.read_bytes()
    stale = sorted(rel for rel in expected if actual.get(rel, expected[rel]) != expected[rel])
    missing = sorted(rel for rel in expected if rel not in actual)
    extra = sorted(rel for rel in actual if rel not in expected)
    if check:
        require(not (stale or missing or extra),
                f"Plugin copy is out of date (stale {stale}, missing {missing}, extra {extra}). Regenerate it with the plugin action.")
    else:
        for rel in stale + missing:
            (PLUGIN_DIR / rel).parent.mkdir(parents=True, exist_ok=True)
            (PLUGIN_DIR / rel).write_bytes(expected[rel])
        for rel in extra:
            (PLUGIN_DIR / rel).unlink()
    return {"plugin": PLUGIN_DIR.relative_to(ROOT).as_posix(), "in_sync": check or not (stale or missing or extra),
            "files": len(expected), "agents": sum(rel.startswith("agents/") for rel in expected),
            **({} if check else {"written": stale + missing, "removed": extra})}


def worktree_hashes(cwd, protect=()):
    """Hash tracked and untracked-unignored files, plus explicitly protected paths even when ignored."""
    paths = listed_paths(cwd)
    nested, followed = {}, set()
    for rel in paths:
        if is_nested_repository(cwd / rel):  # Git lists a submodule or nested checkout as one entry.
            nested.update({f"{rel}/{inner}": digest for inner, digest in worktree_hashes(cwd / rel).items()})
    for spec in protect:
        target = cwd / spec
        if target.is_symlink() or target.is_file():
            followed.add(target.relative_to(cwd).as_posix())
        followed.update(item.relative_to(cwd).as_posix() for item in files_below(target))
    hashes = {rel: file_digest(cwd / rel, follow=rel in followed) for rel in paths | followed
              if (cwd / rel).is_symlink() or (cwd / rel).is_file()}
    return dict(sorted({**nested, **hashes}.items()))


def listed_paths(cwd):
    return {rel.rstrip("/") for rel in git_lines(cwd, "ls-files", "-z", "--cached", "--others", "--exclude-standard")}


def files_below(folder):
    """Files and links below a folder, including those behind linked folders. Each real folder is read once."""
    found, seen, todo = [], set(), [folder] if folder.is_dir() else []
    while todo:
        here = todo.pop()
        if here.resolve() in seen:
            continue
        seen.add(here.resolve())
        try:
            items = sorted(here.iterdir(), reverse=True)
        except PermissionError:
            continue
        for item in items:
            if item.name == ".git":
                continue
            if item.is_symlink() or item.is_file():
                found.append(item)
            if item.is_dir():
                todo.append(item)
    return found


def is_nested_repository(path):
    return path.is_dir() and not path.is_symlink() and (path / ".git").exists()


def file_digest(path, follow=False):
    """Cover what Git tracks: link targets and the executable bit as well as content.

    ``follow`` adds where a link finally leads and the file there, which protects files kept outside the checkout.
    """
    if path.is_symlink():
        link = "link:" + hashlib.sha256(os.fsencode(os.readlink(path))).hexdigest()
        if not follow or not path.exists():
            return link
        target = path.resolve()
        return ":".join([link, hashlib.sha256(os.fsencode(target)).hexdigest(), *([file_digest(target)] if target.is_file() else [])])
    return ("exec:" if path.stat().st_mode & 0o100 else "") + hashlib.sha256(path.read_bytes()).hexdigest()


def dirty_paths(cwd):
    entries, dirty = git_lines(cwd, "status", "--porcelain=v1", "-z", "--untracked-files=all",
                               "--ignore-submodules=none"), []
    while entries:
        entry = entries.pop(0)
        dirty.append(entry[3:])
        if set(entry[:2]) & {"R", "C"}:
            dirty.append(entries.pop(0))  # Rename/copy source path follows the destination.
    # Status paths start at the repository root; Write patterns and hashes start at cwd.
    prefix = "".join(git_lines(cwd, "rev-parse", "--show-prefix")).rstrip("\n")
    dirty = {path[len(prefix):].rstrip("/") for path in dirty if path.startswith(prefix)}
    for path in dirty | listed_paths(cwd):  # Status can hide changes inside a nested repository.
        if is_nested_repository(cwd / path):
            dirty.update(f"{path}/{inner}" for inner in dirty_paths(cwd / path))
    return sorted(dirty)


def snapshot(cwd, out, protect=()):
    cwd, out = Path(cwd).expanduser().resolve(), Path(out).expanduser().resolve()
    require(cwd.is_dir(), "cwd must be an existing directory")
    require(not out.is_relative_to(cwd), "Write snapshots outside the project so they are not reported as changes")
    protect = sorted({protected_path(cwd, spec) for spec in protect})
    head = subprocess.run(["git", "-C", str(cwd), "rev-parse", "HEAD"], capture_output=True, text=True, env=git_env())
    record = {"schema": 2, "cwd": str(cwd), "head": head.stdout.strip() or None, "protected": protect,
              "dirty": dirty_paths(cwd), "files": worktree_hashes(cwd, protect)}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, indent=1) + "\n")
    return {"snapshot": str(out), "files": len(record["files"]), "dirty": record["dirty"], "protected": protect}


def protected_path(cwd, spec):
    """Name a protected path from cwd, even if it is absolute or does not exist yet."""
    target = Path(os.path.normpath(cwd / spec))
    if not target.is_relative_to(cwd):
        target = target.parent.resolve() / target.name
    require(target.is_relative_to(cwd) and target != cwd, f"Protect a path inside the project: {spec}")
    return target.relative_to(cwd).as_posix() + ("/" if spec.endswith("/") or target.is_dir() else "")


def plain_pattern(pattern):
    while pattern.startswith("./"):
        pattern = pattern[2:].lstrip("/")
    return "" if pattern == "." else pattern


def owns(pattern, path):
    """A trailing slash owns a directory tree; otherwise fnmatch, where `*` also crosses `/`."""
    pattern = plain_pattern(pattern)
    if pattern.endswith("/"):
        return path.startswith(pattern) or path == pattern[:-1]
    return not pattern or path == pattern or fnmatchcase(path, pattern)


def pattern_tokens(pattern):
    """Split an fnmatch pattern into `*` and pieces that each match one character."""
    tokens, at = [], 0
    while at < len(pattern):
        end = at + 1
        if pattern[at] == "[":
            close = pattern.find("]", at + (3 if pattern[at + 1:at + 2] == "!" else 2))
            end = close + 1 or end
        piece = pattern[at:end]
        tokens.append("[[]" if piece == "[" else piece)
        at = end
    return tokens


def share_character(first, second):
    # Two character sets that meet do so at, or right beside, a character one of them names.
    named = {ord(char) + step for char in first + second for step in (-1, 0, 1)}
    return first == second or any(fnmatchcase(chr(code), first) and fnmatchcase(chr(code), second) for code in named)


def may_overlap(first, second):
    """Whether two Write patterns could own the same path, including one that does not exist yet."""
    def forms(pattern):
        """Every token list that `owns` accepts for a pattern."""
        pattern = plain_pattern(pattern)
        if not pattern:
            return [["*"]]
        exact = [f"[{char}]" if char in "*?[" else char for char in pattern.removesuffix("/")]
        return [exact, [*exact, "/", "?", "*"]] if pattern.endswith("/") else [exact, pattern_tokens(pattern)]

    def meet(left, right):
        # The last item records that a slash cannot come next: at the start or after another one.
        # A path that ends there is no file either.
        todo, seen = [(0, 0, True)], set()
        while todo:
            state = i, j, slash = todo.pop()
            if state in seen:
                continue
            seen.add(state)
            if i == len(left) and j == len(right) and not slash:
                return True
            a, b = left[i] if i < len(left) else None, right[j] if j < len(right) else None
            if a == "*" or b == "*":  # A star ends here, or takes one more piece of the other side.
                for piece, other, step in ((a, b, (i + 1, j)), (b, a, (i, j + 1))):
                    if piece == "*" != other:
                        todo.append((*step, slash))
                    elif piece is not None and not (slash and piece == "/"):
                        todo.append((*step, piece == "/"))
            elif a and b and share_character(a, b) and not (slash and "/" in (a, b)):
                todo.append((i + 1, j + 1, "/" in (a, b)))
        return False

    return first == second or any(meet(left, right) for left in forms(first) for right in forms(second))


def check_ownership(snapshot_file, owners_file):
    """Pre-dispatch: overlapping or dirty-file ownership. Post-dispatch: changes outside every owner's Write list."""
    base = json.loads(Path(snapshot_file).read_text())
    require(base.get("schema") == 2, "Unsupported snapshot; take a new one")
    owners = json.loads(Path(owners_file).read_text())
    require(isinstance(owners, dict) and owners and all(isinstance(pats, list) and pats and all(isinstance(p, str) and p for p in pats)
                                                         for pats in owners.values()),
            "Owners must map each worker to a non-empty list of path patterns")
    cwd = Path(base["cwd"])
    current = worktree_hashes(cwd, base["protected"])
    universe = sorted(set(base["files"]) | set(current))

    def owners_of(path):
        return sorted(worker for worker, patterns in owners.items() if any(owns(p, path) for p in patterns))

    names = sorted(owners)
    overlaps = []
    for index, first in enumerate(names):
        for second in names[index + 1:]:
            shared = [path for path in universe if {first, second} <= set(owners_of(path))]
            literal = [p for p in owners[first] for q in owners[second] if may_overlap(p, q)]
            if shared or literal:
                overlaps.append({"workers": [first, second], "files": shared, "patterns": sorted(set(literal))})
    changes = {"added": sorted(set(current) - set(base["files"])), "deleted": sorted(set(base["files"]) - set(current)),
               "modified": sorted(path for path in set(current) & set(base["files"]) if current[path] != base["files"][path])}
    changed = sorted(path for paths in changes.values() for path in paths)
    result = {
        "ok": True, "overlaps": overlaps,
        "owned_dirty": [{"file": path, "workers": owners_of(path)} for path in base["dirty"] if owners_of(path)],
        "changes": {path: owners_of(path) for path in changed},
        "unowned_changes": [path for path in changed if not owners_of(path)],
        "multiply_owned_changes": [path for path in changed if len(owners_of(path)) > 1],
        "protected_changes": [path for path in changed
                              if any(path == spec or path.startswith(spec.rstrip("/") + "/") or owns(spec, path)
                                     for spec in base["protected"])],
        "notice": "Ignored files outside protected paths are not tracked. Cross-check each worker's reported touched files."}
    result["ok"] = not any(result[key] for key in ("overlaps", "owned_dirty", "unowned_changes", "multiply_owned_changes", "protected_changes"))
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["validate", "resolve", "claude-plan", "codex-plan", "plugin", "snapshot", "check-ownership"])
    parser.add_argument("--config", type=Path)
    parser.add_argument("--preset", action="append", default=[])
    parser.add_argument("--overlay", type=Path, action="append", default=[])
    parser.add_argument("--mode")
    parser.add_argument("--variant", help="Pool preference only, independent of controller design")
    parser.add_argument("--bias", choices=["low", "default", "high"], help="Selection preference, never a reasoning-effort override")
    parser.add_argument("--burn-account", help="Non-secret account identifier for the selected burn provider")
    parser.add_argument("--burn-endpoint", help="Identified reset/deadline or authorized queue endpoint")
    parser.add_argument("--profile")
    parser.add_argument("--job", help="Role-table assignment, e.g. Expert Builder")
    parser.add_argument("--author-provider", choices=["codex", "gemini", "claude"])
    parser.add_argument("--preferences", type=Path, help="Optional local preferences JSON for inspection only")
    parser.add_argument("--slot", help="Stable job slot from the active mode's bindings")
    parser.add_argument("--role")
    parser.add_argument("--design")
    parser.add_argument("--assignment-kind", choices=["bounded", "controller"], default="bounded")
    parser.add_argument("--ongoing-thread", action="store_true")
    parser.add_argument("--final-review", action="store_true")
    parser.add_argument("--allow-out-of-pool", action="store_true")
    parser.add_argument("--role-override", action="store_true")
    parser.add_argument("--claude-mode", choices=["consultation", "implementation", "orchestration"])
    parser.add_argument("--lean", action=argparse.BooleanOptionalAction, default=None,
                        help="Claude launch without skills, MCP servers or Chrome (default: jobs in lean_jobs)")
    parser.add_argument("--direct", action="store_true", help="Standalone Claude companion assignment, without router pool restrictions")
    parser.add_argument("--cwd")
    parser.add_argument("--prompt-file")
    parser.add_argument("--artifacts")
    parser.add_argument("--resume")
    parser.add_argument("--check", action="store_true", help="plugin: verify the generated plugin copy without writing")
    parser.add_argument("--out", help="snapshot: JSON file outside the project")
    parser.add_argument("--protect", action="append", default=[], help="snapshot: path to watch even if ignored")
    parser.add_argument("--snapshot", help="check-ownership: snapshot JSON")
    parser.add_argument("--owners", help="check-ownership: JSON mapping each worker to its Write patterns")
    args = parser.parse_args(argv)
    try:
        config = load_config(args.config, args.preset, args.overlay, preferences=args.preferences)
        require(not args.direct or args.action == "claude-plan", "--direct applies only to claude-plan")
        require(args.lean is None or args.action == "claude-plan", "--lean applies only to claude-plan")
        if args.action == "plugin":
            require(not (args.config or args.preset or args.overlay or args.preferences), "The plugin copy is generated from the bundled configuration only")
            output = sync_plugin(config, args.check)
        elif args.action == "snapshot":
            require(args.cwd and args.out, "snapshot requires --cwd and --out")
            output = snapshot(args.cwd, args.out, args.protect)
        elif args.action == "check-ownership":
            require(args.snapshot and args.owners, "check-ownership requires --snapshot and --owners")
            output = check_ownership(args.snapshot, args.owners)
        elif args.action == "validate":
            output = {"valid": True, "profiles": len(config["profiles"]), "variant": args.variant or config.get("default_variant"),
                      "modes": list(mode_pools(config, args.variant))}
        else:
            role = args.role or (None if args.job else "qa" if args.action == "claude-plan" else "implementation")
            code = args.profile or (config["claude"]["default_profile"] if args.action == "claude-plan" and not args.slot and not args.job else None)
            mode = args.mode
            claude_mode = args.claude_mode
            if args.direct:
                require(not args.job and not args.slot, "--direct cannot select a job or slot")
                require(not mode, "Standalone --direct does not use a router --mode")
                config = deepcopy(config)
                config["modes"]["direct-claude"] = [{"profile": code}]
                mode = "direct-claude"
                if claude_mode is None:
                    claude_mode = config["claude"]["default_mode"] if args.role is None else (
                        "consultation" if role in REVIEW_ROLES else "implementation")
            output = resolve(config, job=args.job, author_provider=args.author_provider, mode=mode, code=code, slot=args.slot, role=role, design=args.design,
                             assignment_kind=args.assignment_kind, ongoing=args.ongoing_thread, final=args.final_review,
                             allow_out_of_pool=args.allow_out_of_pool, role_override=args.role_override, claude_mode=claude_mode,
                             burn_account=args.burn_account, burn_endpoint=args.burn_endpoint, variant=args.variant, bias=args.bias)
            if args.action.endswith("-plan"):
                require(args.cwd and args.prompt_file and args.artifacts, "Launch planning requires --cwd, --prompt-file, and --artifacts")
                require(len(output["choices"]) == 1 and output["choices"][0]["provider"] == args.action.split("-")[0], "Profile provider does not match the requested adapter")
                output = launch_plan(output, args.cwd, args.prompt_file, args.artifacts, args.resume, args.lean)
        print(json.dumps(output, indent=2))
        return 1 if output.get("ok") is False else 0
    except (KeyError, TypeError, ValueError, OSError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    sys.exit(main())
