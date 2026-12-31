<p align="center">
  <img src="assets/banner.svg" alt="skill-audit — audit an Agent Skill before you publish or install it" width="100%">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/license-MIT-blue" alt="MIT license">
  <img src="https://img.shields.io/badge/version-1.1.0-green" alt="version 1.1.0">
  <img src="https://img.shields.io/badge/python-stdlib%20only-yellow" alt="Python stdlib only">
  <img src="https://img.shields.io/badge/works%20with-Claude%20Code%20%7C%20Codex%20%7C%20Cursor-purple" alt="works with Claude Code, Codex, Cursor">
</p>

# skill-audit

**An Agent Skill that audits other Agent Skills — before you publish them, and before you install someone else's.**

Public skill registries passed a million listings in under a year. Nearly half are duplicates or near-duplicates, most copies in the wild never receive their author's updates, and only about a fifth declare a version. The failures are not exotic. They are mechanical, repeatable, and catchable before they embarrass you:

- a `description` written like a résumé ("Expert GIS analyst with 18 years of experience") that no real user request will ever match, so the skill **never triggers**;
- no `version`, so every copy ever installed is silently stale forever;
- no `LICENSE`, so nobody may legally reuse the skill however public the repo looks;
- a persona template with zero executable workflow — identity claims do not change agent behavior, procedures do;
- your email, home-directory path, an API token, or a Discord invite hiding in a file you are about to make public;
- a name or trigger description that collides with a skill already installed, so the two fight over every request.

`skill-audit` checks all of that in one pass, scores the package, and tells you the single highest-leverage fix.

---

## Quick start

### As a skill (recommended)

Install the folder wherever your agent loads skills, then just ask:

> "Audit this skill before I publish it."
> "Is this skill safe to install?"
> "My skill never triggers. Why?"

The agent runs the mechanical audit, reads the `SKILL.md` with reviewer judgment, simulates a fresh agent against the eval prompts, and reports score → errors → warnings → highest-leverage fix.

### Standalone (no agent needed)

The auditor is a single stdlib-only Python script:

```bash
# audit one package
python3 scripts/audit_skill.py path/to/skill-dir

# also check name collisions / description overlap against a collection
python3 scripts/audit_skill.py path/to/skill-dir --siblings ~/.claude/skills

# machine-readable output for CI
python3 scripts/audit_skill.py path/to/skill-dir --json
```

Exit code is `1` when publish-blocking errors are found, `0` otherwise — drop it straight into CI or a pre-commit hook.

---

## What it checks

| Area | Checks | Why it matters |
|---|---|---|
| **Discovery** | Frontmatter present; `name` kebab-case and matching the folder; `description` length; trigger phrasing ("use when…"); negative boundary | Agents match requests against the description. No triggers, no invocation — the #1 silent failure |
| **Collisions** | Same `name` as a sibling skill; description overlap > 50% with a sibling | Two skills fighting over the same requests means neither fires reliably |
| **Behavior** | Persona-template smell ("you are a senior expert…" with few concrete steps); guardrails stated; body size sane | Persona text doesn't change behavior. Workflows, decision rules, and "never do X" do |
| **Package** | `scripts/`, `examples/`, `evals/`, `references/`, `README.md`, `LICENSE`, declared `version` | The difference between a prompt and a reusable, maintainable skill |
| **Safety** | Emails, macOS/Linux/Windows home paths, API tokens, Discord invite links anywhere in the package | Leaked personal data in a public repo is a publish blocker, not a style issue |

<p align="center">
  <img src="assets/scoring.svg" alt="Scoring: 100 minus 25 per error, 5 per warning" width="80%">
</p>

---

## Example

Auditing a typical persona-template skill:

```markdown
---
name: urban-planner
description: Expert urban planner with 18 years of experience.
---
You are a senior urban planner. You are a world-class expert in
comprehensive planning, zoning, and transit-oriented development...
```

```text
$ python3 scripts/audit_skill.py urban-planner
Auditing urban-planner

[WARN ] description  no trigger phrasing ('use when...'); say WHEN to use it, not only what it is
[WARN ] version      no version declared; copies in the wild can never tell they are stale
[WARN ] body         reads like a persona template ('you are a senior expert...') with few concrete steps; add a real workflow
[WARN ] body         no guardrails stated; say what the skill must NOT do
[WARN ] structure    no scripts/ (executable workflow)
[WARN ] structure    no examples/ (worked example)
[WARN ] structure    no evals/ (test prompts)
[WARN ] structure    no references/ (deep detail)
[WARN ] structure    no README.md; humans landing on the repo get no pitch
[WARN ] license     no LICENSE; public visibility alone grants no reuse rights
[OK   ] privacy      no emails, home paths, tokens, or invite links found

Score: 50/100  (0 errors, 10 warnings)
Publishable; warnings are where quality is won.
```

The highest-leverage fix is almost always the description. Rewrite it in the words a real user would type:

> Analyze a development proposal or zoning question. Use when the user asks whether a project fits local zoning, wants a TOD assessment, or needs a comprehensive-plan review. Do not use for traffic engineering calculations or legal advice.

More worked material lives in [`examples/worked-audit.md`](examples/worked-audit.md), and the full human review checklist is in [`references/checklist.md`](references/checklist.md).

---

## How the audit flows

```mermaid
flowchart LR
    A[Skill package] --> B[Mechanical audit<br/>scripts/audit_skill.py]
    B --> C[Reviewer read<br/>description · workflow · guardrails]
    C --> D[Fresh-agent test<br/>evals/ prompts, no prior context]
    D --> E[Report<br/>score → errors → warnings → top fix]
```

The script catches what is mechanical. The agent layer judges what is not: would this description match a real request, is there an executable workflow, do the examples show real input → real output?

---

## Repository layout

```text
skill-audit/
├── SKILL.md                  # the skill itself: workflow + rules
├── README.md                 # you are here
├── LICENSE                   # MIT
├── assets/
│   ├── banner.svg
│   └── scoring.svg
├── scripts/
│   └── audit_skill.py        # stdlib-only auditor, CI-friendly exit codes
├── references/
│   └── checklist.md          # full human review checklist
├── examples/
│   └── worked-audit.md       # persona-template skill, audited end to end
└── evals/
    └── test-prompts.md       # fresh-agent test prompts with pass criteria
```

---

## FAQ

**Does a high score mean the skill is good?**
It means the package is discoverable, complete, versioned, licensed, and not leaking personal data. Whether the workflow itself is *right* still needs the fresh-agent test and your judgment — which is why the skill runs both.

**Can I audit a skill I didn't write, before installing it?**
Yes, and you should. A skill is code your agent will run. The audit flags leaked data and missing structure; the skill instructions also tell the agent to read every shipped script end-to-end before installing. This is not a substitute for a security review.

**Why is a missing license only a warning?**
Because it doesn't break the skill — it breaks reuse. Public visibility on GitHub grants no rights; without a license, others legally can't copy or modify your work. If you want adoption, add MIT (or your choice) before publishing.

**My description is long and detailed. Why the warning?**
Descriptions over ~1024 characters get truncated or diluted in matching. Front-load the trigger phrases; move detail into the body and `references/`.

---

## New in 1.1.0

```bash
python3 scripts/audit_skill.py path/to/skill --fix
python3 scripts/audit_skill.py path/to/skill --registry
python3 scripts/audit_skill.py path/to/skill --stale-check path/to/upstream
python3 scripts/audit_skill.py path/to/skill --trigger-sim "audit my skill" --trigger-sim "check this SKILL.md"
```

`--fix` applies only mechanical fixes (version stub, MIT LICENSE) and
reports folder renames instead of doing them silently. `--registry`
is a best-effort GitHub search for duplicates and says so when the
lookup is unavailable. `--trigger-sim` scores sample user phrasings
against the description's vocabulary.

## Roadmap

- [x] Registry lookup: check name availability and duplicate listings before publishing
- [x] Description trigger simulator: score a description against sample user phrasings
- [x] Stale-copy detector: compare an installed skill against its upstream version
- [x] `--fix` mode for the mechanical issues (add version stub, LICENSE, folder rename)

## Contributing

Issues and PRs welcome — especially new failure modes you've seen in the wild. If a skill failed you quietly, that story is a check waiting to be written.

## License

MIT © NikolasCH-EN
