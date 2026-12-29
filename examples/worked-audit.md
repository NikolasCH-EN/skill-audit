# Worked example

Auditing a persona-template skill:

```markdown
---
name: urban-planner
description: Expert urban planner with 18 years of experience.
---
You are a senior urban planner. You are a world-class expert in
comprehensive planning, zoning, and transit-oriented development...
```

```bash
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
```

Highest-leverage fix — rewrite the description in user language:

> Analyze a development proposal or zoning question. Use when the user
> asks whether a project fits local zoning, wants a TOD assessment, or
> needs a comprehensive-plan review. Do not use for traffic engineering
> calculations or legal advice.

Then add one real workflow (inputs → checks → verdict format) before
adding anything else.
