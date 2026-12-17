# Design review checklist

Run this before a component's issue is marked **Done** in [the issue list](ISSUES.md), and when reviewing
someone else's component. It checks that the component looks and behaves like the rest of the library.
The definition of done in [AGENTS.md](../AGENTS.md) still applies; this list adds the design checks.

**How to check:** use the gallery with the Windows renderer, not `offscreen` (see the
[Windows verification guide](VERIFICATION.md)). Capture light and dark for each preset. Record the result in the
component's issue as: commit, presets and modes checked, and any item that failed (as a new issue ID).

## 1. Consistency with the library

- [ ] Heights match the other controls of the same size (`control_height` sm / md / lg).
- [ ] Corner radius uses the same steps as neighbouring controls; nested shapes use a smaller inner radius.
- [ ] Spacing and padding come from the spacing scale; no odd values like 7 px or 13 px.
- [ ] Text uses the library's type roles (body, caption, heading…), not new sizes or weights.
- [ ] The focus ring looks the same as on Button and TextInput: same width, colour and offset.
- [ ] Hover and pressed states follow the same pattern as similar controls (in dark mode, hovers lighten).
- [ ] Icons come from the library set, at the standard icon size, with one meaning each.
- [ ] Placed next to Button, TextInput and ComboBox in a row, its baseline and height line up.

## 2. Tokens and theming

- [ ] Every colour, size, spacing and duration comes from `ThemeSnapshot.control(<kind>)`; no literals in paint
  code or QSS.
- [ ] Overriding one of its tokens in a theme document changes it, and nothing else.
- [ ] It looks right in every preset (Minimal, Enterprise, Mist), light and dark, and with a few accents,
  including a light accent such as yellow.
- [ ] Switching theme or mode while it is visible updates it without losing state.
- [ ] Compact, normal and comfortable density all look intentional.

## 3. States

- [ ] Every state in the spec is visible in the gallery.
- [ ] No state changes its size or moves neighbouring widgets (no layout shift).
- [ ] Selected, checked, error and disabled each have a cue besides colour (shape, icon, weight, text).
- [ ] Disabled is clearly disabled but still readable.

## 4. Contrast

- [ ] Text on its background: at least 4.5:1 (3:1 for large or bold text).
- [ ] Borders, focus rings, indicators and progress fills: at least 3:1 against what is next to them.
- [ ] Hover and selection backgrounds are distinguishable from the surface they sit on.

## 5. Keyboard and screen reader

- [ ] Reachable with Tab, in a sensible order; every action works without a mouse.
- [ ] Keys match the spec; Escape closes what it opened and returns focus to where it came from.
- [ ] Narrator reads a useful name, role and value, and announces changes without flooding.

## 6. Layout, text and scaling

- [ ] Long labels elide or wrap as the spec says; nothing is cut off mid-glyph.
- [ ] Pseudo-translated (longer) text and right-to-left layout both work.
- [ ] Crisp at 150% and 200% scaling: no blurry icons, no 1 px gaps or doubled borders.
- [ ] Narrow widths degrade cleanly.

## 7. Motion

- [ ] Animations are short and calm, use the theme's duration and easing, and never move the layout.
- [ ] With reduced motion on, changes are instant and the state is still clear.
- [ ] Nothing keeps animating when hidden, finished or disabled.

## 8. Behaviour and API

- [ ] Follows the [API guidelines](API_GUIDELINES.md): constructor order, option names, getter/setter pairs.
- [ ] State signals fire on any change and not for the same value; user-action signals fire only from the user.
- [ ] Repeated use works: open/close, begin/finish, add/remove many times in a row without errors or leaks.
