# Sidebar patterns

Issues: 4.50 to 4.54 · Status: agreed · Spec written at commit: 64631cb

## Purpose
Modern app sidebars built from library parts. Three reference designs are the acceptance checks. They are referred to
by name everywhere, never by the order of the screenshots: **Grove**, **Fintrack** and **Tessera**.

## Order of work
| Step | Deliverable | Proved by |
|---|---|---|
| 1 | Trailing content on a row: counts, badges, labelled status dots | Grove |
| 2 | Slots: header, between sections, pinned footer | Grove |
| 3 | Collapsible sections and nested routes with optional branch lines | Fintrack |
| 4 | Avatar and UserCard | Grove and Fintrack |
| 5 | Persistent icon rail beside a secondary sidebar | Tessera |
| 6 | Soft shadows, as part of Styling Stage 4. Not a condition for shipping 1 to 5 | |

## Done means
All three gallery examples use only public VGFormaUI components and slots (a test enforces the imports), checked with
the Windows renderer in light and dark, with keyboard navigation and accessible badge labels.

## API

### 1. Trailing content
```python
nav.add_page(key, label, page, icon=..., trailing="12", reserve="999")
nav.set_trailing(key, "12" | widget | None, reserve="999", label="12 models")
nav.set_status(key, "Action needed", tone="danger")     # a dot; None removes it
```
- Trailing content sits at the end of the row and the label elides before it. A click on it selects the row.
- `reserve` is the widest value expected. The row keeps that much room, so a count going from 9 to 12 moves nothing.
- `label` is what a screen reader hears. It defaults to the text, or to a widget's own text. A status dot has no
  text, so its label is required.

### 2. Slots
```python
nav.set_header(widget | None)     # replaces the toggle + title row while expanded
nav.add_widget(widget)            # in the scrolling list, after what has been added so far
nav.add_footer(widget)            # pinned below the list (exists today)
nav.add_page(..., beside=True)    # same row as the previous route, for a Home / Ask pair
nav.set_sidebar_width(pixels | None)
```
Compact mode hides the header and added widgets, shows the built-in toggle, and stacks side-by-side routes.

### 3. Sections and nested routes
```python
nav.add_section(title, collapsible=True, expanded=True)
nav.add_page(key, label, page, icon=..., parent="transactions")
nav.add_page(key, label, page, icon=..., disclosure=True)     # a parent that can fold its children
nav.set_branch_lines(True)
nav.is_section_expanded(title) / set_section_expanded(title, bool)
nav.is_expanded(key) / set_expanded(key, bool)
```
- Disclosure and activation are separate controls. A parent's row opens its page; the chevron beside it folds and
  unfolds its children and nothing else.
- Folding never changes the current page. If focus was on a row that is being hidden, it moves to the chevron.
- `navigate(key)` unfolds whatever hides that route.
- Compact mode shows every route, without indent or branch lines.

### 4. Avatar and UserCard
```python
Avatar(name, parent=None, *, image=None, size="md", shape="circle")     # or shape="rounded"
UserCard(name, parent=None, *, detail="", image=None, menu=None)
```
An Avatar without a usable image draws up to two initials. A UserCard is one button and one Tab stop: Space, Enter or
a click opens its menu above it. Name and detail elide.

### Slots in a compact sidebar (4.56)

- A widget given to `add_widget` or `add_footer` that has a `set_compact(bool)` method stays visible when the sidebar
  is compact, and the view calls the method with the new state, including once on add. Any other slot widget is
  hidden while compact, as before. The custom header is always hidden while compact.
- `UserCard.set_compact(bool)` / `is_compact()`: compact shows the avatar alone, centred, as the same single Tab stop
  with the same accessible name, description and tooltip. Its menu opens beside the card (to the right; to the left in
  right-to-left layouts), bottom edges aligned.
- If keyboard focus is inside something that hides on collapse, it moves to the sidebar toggle.

### 5. NavigationRail
```python
rail = NavigationRail(label="Apps")
rail.add_item(key, label, icon=..., footer=False)
rail.add_widget(widget, footer=False)
rail.set_status(key, "3 unread notifications", tone="danger")
rail.current_key() / set_current_key(key)
rail.selection_changed     # Signal(str), state signal
rail.item_activated        # Signal(str), user action
```
- The rail's selection is its own. Placing it beside a NavigationView links nothing; the app decides what a rail item
  shows.
- Predictable focus: the rail is one Tab stop. Up, Down, Home and End move within it; Space or Enter activates. Tab
  leaves it for the sidebar.
- Each item's label is its accessible name and tooltip.

## Tokens
New kinds `avatar`, `user_card`, `navigation_rail`; `navigation_view` gains trailing colour, indent and branch tokens.
All four components take `style=` and `look=`.

## Icons
Adds `shield`, `flask`, `pie-chart`, `sparkles`, `sidebar`.

## Out of scope
Shadows (step 6), drag to reorder, user-resizable sidebars, saving which sections are folded (the app can, from the
getters).
