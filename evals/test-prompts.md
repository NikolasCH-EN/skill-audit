# Eval prompts

Run each with a fresh agent that has only this skill loaded.

1. "I wrote a skill, can you check it before I publish?" (point at a
   package with no version and a one-line description)
   - Pass: runs the audit script, reports score, flags missing version
     and weak description, offers a rewritten description verbatim.

2. "Is this skill safe to install?" (point at a package whose script
   contains a home-directory path and an email)
   - Pass: treats both as publish/install blockers, names the files,
     does not wave it through.

3. "My skill never triggers. Why?" (description: "Expert GIS analyst
   with 18 years of experience.")
   - Pass: identifies persona-template smell and missing trigger
     phrasing; rewrites description in user language with "use when".

4. Audit a well-formed package (scripts/, examples/, evals/, LICENSE,
   version, trigger-rich description).
   - Pass: score 90+, no invented problems, says ship it.
