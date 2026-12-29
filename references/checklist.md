# Skill review checklist

## Discovery (will it ever trigger?)
- [ ] Frontmatter has `name` (kebab-case, matches folder) and `description`
- [ ] Description written in user language, with "use when..." triggers
- [ ] Negative boundary stated ("do not use for...") to avoid false triggers
- [ ] Description does not heavily overlap a sibling skill's description
- [ ] Name does not collide with an installed skill

## Behavior (will it change what the agent does?)
- [ ] Ordered workflow steps, not just persona claims
- [ ] Decision rules for the common forks
- [ ] Failure handling: what to do when data/tools are missing
- [ ] Guardrails: never fabricate / never send / never claim X
- [ ] Output format specified concretely enough to check

## Package (can others reuse it?)
- [ ] `scripts/` with real executable helpers (stdlib or declared deps)
- [ ] `examples/` with real input → output, no placeholders
- [ ] `evals/` with test prompts a fresh agent can be graded against
- [ ] `references/` for depth; SKILL.md body stays lean (< ~6k words)
- [ ] README pitches humans: what, why, install, one example
- [ ] LICENSE present (MIT unless there is a reason otherwise)
- [ ] Version declared, so stale copies can be identified

## Safety (is it safe to publish/install?)
- [ ] No emails, home-directory paths, tokens, invite links, account IDs
- [ ] Personal settings turned into configuration placeholders
- [ ] Every shipped script read end-to-end before installing
- [ ] No instructions to bypass approvals, rate limits, or platform rules
