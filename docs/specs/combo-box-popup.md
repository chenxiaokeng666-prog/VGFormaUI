# ComboBox popup

Issue: 3.7 · Status: implemented, manual checks open · Spec written at commit: 4d64c94

## Purpose
Make the ComboBox option list look and open like Menu: same rounded surface, shadow and screen-edge placement.
This changes only the popup. The closed control is untouched.

## Qt base
Still `QComboBox` with Qt's own popup container and view. Qt keeps the model, keyboard handling, type-ahead,
`activated` and accessibility. The library makes the container translucent, paints it with `paint_surface` and sets
its geometry with `place_popup`. Do not style the combo frame with QSS (see the crash note in the theme skill and code history).

## Placement
- Below the control with leading edges aligned, `anchor_gap` apart; above when there is no room below.
- At least as wide as the control, wider when the options need it, never outside the screen's work area.
- Tall enough for `maxVisibleItems()` rows, then it scrolls.

## States
Unchanged: the chosen value keeps its selection fill and marker bar, and the highlighted row keeps its hover fill.

## Tokens
`combo_box` keeps its existing `popup_*` and `option_*` tokens and gains `shadow`, `shadow_size` and `anchor_gap`, with the
same defaults as `menu` and `popup`.

## API
None added.

## Keyboard and screen reader
Qt's, unchanged. Escape closes without changing the value. A click in the shadow margin counts as a click outside.

## Motion
None. Qt's combo scroll effect is switched off while opening, because it draws the window opaque.

## Tests
Placement below, above and right-to-left; width; row limit; repeated opening; painted tokens; click in the shadow;
editable combo; the existing keyboard, activation and destruction tests.
