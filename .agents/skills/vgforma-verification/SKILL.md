---
name: vgforma-verification
description: Verify VGForma UI code changes, reproduce Qt regressions, inspect the gallery and validate packaged wheels and resources.
---

# Verification and delivery

Use the commands in [AGENTS.md](../../../AGENTS.md) from the library root with its virtual
environment. Choose checks proportionate to the affected surface.

- Reproduce a bug with a focused test where feasible. Use `tests/unit` for theme resolution
  and `tests/widget` for Qt behavior. Run the focused tests, then the full suite and Ruff for
  code changes. Use the offscreen configuration in `tests/conftest.py` for unattended tests.
- For widget changes use the native Windows renderer in the
  [verification guide](../../../docs/VERIFICATION.md). Inspect light and dark renders,
  including popups separately. Verify the capture resolves real Segoe UI font weights.
  Check focus, rapid input, switching themes while active, and destroying widgets with
  pending callbacks. Test repeated lifecycles when changing ownership or signal connections.
  If a native crash occurs, isolate it in a subprocess and inspect its exit code.
- For packaging, resource, dependency or public export changes build the distribution.
  Test the wheel in an isolated environment outside the checkout. Clear source-path overrides
  and check `vgforma_ui.__file__` before testing imports, theme resources and gallery startup.
  Track frozen builds separately from wheel checks. Use the guide's one-folder smoke check
  to verify all preset files and vector icons from outside the checkout.
- For guidance-only changes check local links, skill metadata and routing. Report what ran,
  which platform was used, and which visual, accessibility or packaging checks remain unverified.
