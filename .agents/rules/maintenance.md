# Maintaining VGForma UI guidance

Apply these rules to every library change, including changes to the guidance itself.

- Start at [AGENTS.md](../../AGENTS.md). Keep shared engineering requirements and the skill
  index there. Keep task-specific procedures in the corresponding skill. Tool-specific entry
  files should point to the shared instructions so different assistants see the same rules.
- Check the affected code, tests and documentation before changing a rule. Distinguish
  implemented behavior, approved project decisions and proposed roadmap items. Preserve
  project requirements when correcting an implementation that violates them.
- During final review, check for changes to public APIs, component patterns, theme ownership,
  accessibility, dependencies, test commands, build steps and reproducible failure modes.
  Update affected skills or rules alongside the change if following them would now produce
  incorrect or incomplete work. Leave accurate instructions unchanged.
- Prefer a regression test for a bug. Add a short explanation to a skill when a future
  maintainer needs it to avoid a non-obvious trap. Keep run logs, machine paths, changing
  test counts, private data and one-off workarounds out of permanent guidance.
- Extend an existing skill where possible. For a distinct recurring workflow create
  `.agents/skills/vgforma-<topic>/SKILL.md` with YAML `name` matching its directory and
  a `description` identifying when to use it. Add a relative link to the root skill index.
  Check all affected links and frontmatter after renaming, moving or removing guidance.
- Update the README and changelog when the public API changes. Update the roadmap when an
  agreed milestone or decision changes. Report material guidance changes and verification
  gaps with the implementation. Guidance updates do not authorize releases or external actions.
