# Notes for AI coding agents

VGForma UI is a PySide6 component library. Read `docs/ROADMAP.md` (what to build next) and
`docs/SPECIFICATION.md` (the long-term reference) before adding components.

## Before editing VGForma UI

Read this file, [maintenance rules](.agents/rules/maintenance.md) and each applicable skill below.
If your tool has no skill loader, open the linked Markdown directly. Paths inside the skills
are relative to this repository root. For overlapping work, apply all relevant skills.

| Work | Read |
|---|---|
| Widgets, layouts, icons, interactions, motion or gallery examples | [Component skill](.agents/skills/vgforma-components/SKILL.md) |
| Colours, tokens, QSS, presets, theme transitions or Windows backdrops | [Theme skill](.agents/skills/vgforma-themes/SKILL.md) |
| Providers, lists, models, delegates, selection or large data | [Data skill](.agents/skills/vgforma-data/SKILL.md) |
| Tests, debugging, packaging and verification of any code change | [Verification skill](.agents/skills/vgforma-verification/SKILL.md) |

Review the current working tree before editing. Preserve concurrent work. Read
[the roadmap](docs/ROADMAP.md) for priorities and [the specification](docs/SPECIFICATION.md)
for design details. The roadmap takes precedence where they disagree. Confirm implemented
behavior in the source and tests before describing it as shipped.

For customization and public extension points, read the [flexibility study](docs/FLEXIBILITY_STUDY.md)
and [current customization guide](docs/CUSTOMIZATION.md). Keep schema 1 themes compatible.

Before finishing, check whether the change affects the rules or skills and update the affected
guidance in the same change when needed.

## Working with other agents

Several AI assistants work on this repository, sometimes at the same time. These rules apply to all of them.

- **One editor per area.** Before editing, check `git status` and the latest commit. If files in your area have
  uncommitted changes you did not make, another agent may be working there: leave them alone and say so instead
  of editing over them. When working in parallel, use a separate git worktree or branch per agent; the owner merges.
- **Re-read before you write.** If a file changed since you read it, read it again and apply your change to the
  current text. Never paste back an older copy. `docs/ROADMAP.md`, `CHANGELOG.md`, `README.md` and
  `src/vgforma_ui/__init__.py` are edited most often: change only the lines you need, and check you are not adding
  something that is already there.
- **Small, finished commits.** Commit one finished step at a time so other agents start from a known state. Do not
  commit, push, release or delete unless the owner asked in this session.
- **Reviews are read-only.** When asked to review or check, do not change files until the owner asks. Name the
  commit you reviewed. Cite findings as `file:line` and say how you verified each one (read, test, render).
- **One shared issue list.** Record findings in [docs/ISSUES.md](docs/ISSUES.md) with an ID, `file:line`, priority,
  status and the commit checked. Add to it and update statuses; do not start a separate list. Close an item only
  when the code and a test show it is fixed.
- **Same verification for everyone.** Run the commands below. Do visual checks with the Windows renderer, not
  `offscreen`: the offscreen fallback font has no semibold or bold faces, so headings look regular there.
- **Code and tests are the truth.** If a review, study or another agent's report disagrees with the code, trust the
  code and tests, and say so. Dated reviews (`docs/STATUS_REVIEW.md`, `docs/FLEXIBILITY_STUDY.md`,
  `docs/COMPONENT_STUDY.md`) describe the commit they name, not today.
- **Model-neutral guidance.** Shared rules contain no tool-specific syntax or model names. Anything specific to one
  tool goes in its own entry file (`CLAUDE.md`, `GEMINI.md`, `.cursor/rules/`, `.github/copilot-instructions.md`).
- **The owner decides.** Releases, pushes, new dependencies, licences, public API breaks and roadmap priorities
  are the owner's decisions. Propose them; do not make them.

## Signal semantics

- State signals fire whenever state changes, including changes made through public setters.
  Reapplying the same value emits no state signal.
- Library commit and user-action signals fire only when the user completes the corresponding
  interaction. Programmatic setters do not emit them.
- Preserve the documented behavior of inherited Qt signals and methods.

## Commands

```powershell
.venv\Scripts\python -m pytest            # all tests (offscreen Qt)
.venv\Scripts\python -m ruff check src tests tools
.venv\Scripts\python -m vgforma_ui.gallery
.venv\Scripts\python tools\titlebar_check.py  # after touching TitleBar: checks the real Windows frame
.venv\Scripts\python -m build             # wheel + sdist into dist/
```

Follow the [Windows verification guide](docs/VERIFICATION.md) for native screenshots and the
PyInstaller one-folder release gate.

## Rules

- **Independent code only.** Never copy or adapt code, QSS, tests, icons or images from PyQt-Fluent-Widgets /
  QFluentWidgets (GPLv3) or any other library. No new runtime dependency without an entry in
  `THIRD_PARTY_NOTICES.md`.
- **No app code.** Nothing from VGLense, Vaultora or any other Paam Steps app goes in here, and the library never
  imports them.
- **Core never imports** `vgforma_ui.gallery`.
- **Component tokens.** Resolve defaults from semantic roles and metrics in the theme layer.
  New paint and stylesheet work reads component tokens for colours, sizes, spacing and timing.
  Read them with `ThemeSnapshot.control(kind)`; Button variants are `button.<variant>`.
- **Native subclasses.** Subclass the matching Qt widget and keep its methods and signals. Use Qt signals; no
  custom event bus.
- **Scoped styling.** Mark widgets with `set_props(self, vgf="<kind>", ...)` and add rules for that kind to
  `build_stylesheet`. Never call `QApplication.setStyleSheet`, `setStyle` or `setPalette` from a component.
- **No layout shift.** Focus, hover, error and busy states must not change a control's size.
- **Accessibility.** Every interactive component is keyboard reachable, has an accessible name, and never shows
  state by colour alone.
- **GUI thread only** for widgets and models. Large data goes through model/view, never one widget per row.
- **Definition of done** for a component: tests in `tests/widget`, a gallery page showing all its states, an export
  in `__init__.py`, a CHANGELOG line, and light and dark checked.
- **Spec first, review last.** Before coding a new component, write its spec in `docs/specs/` from the
  [component spec template](docs/COMPONENT_SPEC_TEMPLATE.md). Before marking it Done, run the
  [design review checklist](docs/DESIGN_REVIEW_CHECKLIST.md). Shape public APIs by the
  [API guidelines](docs/API_GUIDELINES.md).
- Don't build many shallow components at once. Finish one properly, then the next.
