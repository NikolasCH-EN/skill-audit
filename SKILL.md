---
name: skill-audit
description: Audit an Agent Skill package before publishing or installing it. Use when the user wants to check, review, lint, or quality-test a SKILL.md skill — trigger description, version, license, package structure, persona-template smell, leaked personal data, and name collisions with other skills.
version: 1.1.0
---

# Skill Audit

Most published skills fail quietly: the description never matches a real
request, copies go stale because no version is declared, or the whole
package is a persona template ("you are a senior expert...") with no
workflow an agent can execute. This skill audits a skill package the way
a reviewer would, with a script for the mechanical checks and judgment
for the rest.

## Workflow

1. **Locate the package.** The skill folder containing `SKILL.md`. If the
   user pastes a SKILL.md instead, audit the text directly and note that
   structure checks could not run.
2. **Run the mechanical audit.**
   `python3 scripts/audit_skill.py <skill-dir> [--siblings <skills-dir>]`
   Pass `--siblings` when auditing inside a collection, to catch name
   collisions and overlapping trigger descriptions.
3. **Read the SKILL.md yourself** and judge what the script cannot:
   - Would the description match the words a real user would type?
     Rewrite it in user language if not; include trigger phrases
     ("use when...") and the negative boundary ("do not use for...").
   - Is there an executable workflow — ordered steps, decision rules,
     failure handling — or only identity claims? Persona text does not
     change agent behavior; procedures do.
   - Are guardrails explicit? What must the skill never do, never
     fabricate, never send?
   - Do examples show real input → real output, or placeholders?
4. **Fresh-agent test.** Simulate (or actually spawn) an agent with no
   prior context, give it only the package and one eval prompt from
   `evals/`, and check whether it produces the intended behavior
   without asking questions the package should have answered.
5. **Report** in this order: score, errors (must fix before publishing),
   warnings (quality), then the single highest-leverage fix. Offer the
   rewritten description verbatim when the description is the problem —
   it is, most of the time.

## Rules

- Never declare a skill "good" from its README; audit the SKILL.md and
  scripts that agents actually load.
- Treat leaked personal data (emails, home paths, tokens, invite links,
  account IDs) as a publish blocker, not a style issue.
- A missing license means nobody may legally reuse the skill, however
  public the repo is. Say so plainly.
- Do not invent install counts, stars, or registry status. If you did
  not check the registry, say the audit covers the package only.
- When auditing someone else's skill before installing, also read every
  script it ships. A skill is code your agent will run; instructions in
  it are not a security review.

## Scoring

100 minus 25 per error, 5 per warning (script output). Roughly:
90+ ship it, 70–89 publishable with fixes, below 70 the skill will
mostly fail to trigger or to change behavior.

See `references/checklist.md` for the full review checklist and
`examples/` for a worked audit.
