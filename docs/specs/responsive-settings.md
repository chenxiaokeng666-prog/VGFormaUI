# Responsive settings and navigation

Issue: 4.58 · Status: built · Spec written at commit: 6abd5a9

## Settings rows

`SettingsRow(title, control, …, responsive=True)` and the equivalent option on
`SettingsCard` let a row use its local width. It keeps the control at the trailing
edge while the title, icon and control fit. At narrower widths the control moves
below the title and description. It also stacks when the description would take
more vertical space beside the control than the entire stacked row. The existing
size hints and theme spacing set the threshold, so fonts and translated labels affect it.

The same widget and label buddy are retained through a change. The layout reports
height for width so scroll areas and adjacent rows can allocate the extra height.
Qt owns focus, tab order and visibility. In RTL the positions mirror. Section
dividers stay aligned with their labels. An app may still hide the control.

## Sidebar

`NavigationView(auto_compact_width=800)` collapses below the given width in Qt
logical pixels. The option is disabled by default. At or above the threshold the
sidebar expands. Selecting a mode with the toggle or `set_compact()` explicitly
sets the mode and takes precedence over automatic sizing. Call
`reset_compact_preference()` to return to width-based sizing.

The same routes and controls are kept. `compact_changed` describes effective state
and fires only when it changes. The existing focus and compact account behavior
apply to automatic transitions too. No new animation.

## Gallery and verification

The Settings example opts in to responsive rows and the gallery shell demonstrates
automatic compact mode. Verify wide and narrow layouts with the Windows renderer.
Tests cover local thresholds, focus and state retention, hidden controls, RTL,
embedded Qt layout sizing and manual sidebar overrides.
