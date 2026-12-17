"""Three sidebars built from library parts: Grove, Fintrack and Tessera.

They are the acceptance checks for docs/specs/sidebar-patterns.md, on sample data. They import only the public
``vgforma_ui`` API, which a test enforces.
"""
from __future__ import annotations

from PySide6.QtCore import QCoreApplication, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import QWidget

from vgforma_ui import (
    Avatar,
    Badge,
    Button,
    Card,
    Column,
    IconButton,
    LinkButton,
    Menu,
    NavigationRail,
    NavigationView,
    ProgressBar,
    ProgressRing,
    Row,
    Spacer,
    Text,
    UserCard,
    themed_icon,
)


def tr(text: str) -> str:
    return QCoreApplication.translate("SidebarExamples", text)


def _tile(icon: str, color: str) -> QIcon:
    """A coloured app tile with a white glyph, as an app would supply from its own artwork."""
    pixmap = QPixmap(72, 72)
    pixmap.fill(Qt.GlobalColor.transparent)
    with QPainter(pixmap) as painter:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(color))
        painter.drawRoundedRect(QRectF(0, 0, 72, 72), 20, 20)
        painter.drawPixmap(14, 14, themed_icon(icon, role="#ffffff").pixmap(44, 44))
    return QIcon(pixmap)


def _colored(icon: str, color: str) -> QIcon:
    return themed_icon(icon, role=color)


def _page(title: str) -> QWidget:
    return Column(
        Text(title, variant="title"),
        Text(tr("Sample page. The sidebar on the left is the example."), variant="muted"),
        Spacer(), gap=2, padding=4,
    )


def _add(nav: NavigationView, key: str, label: str, icon: str | QIcon, **options) -> None:
    nav.add_page(key, label, _page(label), icon=icon, **options)


def _collapse_button(nav: NavigationView) -> IconButton:
    button = IconButton("sidebar", tr("Collapse sidebar"))
    button.clicked.connect(lambda: nav.set_compact(True))
    return button


def _account_menu(parent: QWidget) -> Menu:
    menu = Menu(parent=parent)
    menu.add_item(tr("Profile"), icon="user")
    menu.add_item(tr("Preferences"), icon="settings")
    menu.add_item(tr("Sign out"), icon="power")
    return menu


# ---- Grove ------------------------------------------------------------------------------------------------------

def grove_example() -> NavigationView:
    nav = NavigationView()
    nav.set_sidebar_width(272)

    name = Button(tr("Grove"), variant="ghost")
    name.setAccessibleName(tr("Switch workspace"))
    workspace = Menu(parent=name)
    for option in ("Grove", "Orchard", "Meadow"):
        workspace.add_item(option)
    name.clicked.connect(lambda: workspace.popup(name.mapToGlobal(name.rect().bottomLeft())))
    nav.set_header(Row(
        Avatar(tr("Grove"), shape="rounded", style={"background": "#d92d16", "foreground": "#ffffff"}), name, Spacer(),
        IconButton("bell", tr("Notifications")), IconButton("search", tr("Search")), _collapse_button(nav),
        gap=1, align="center",
    ))

    _add(nav, "home", tr("Home"), "home")
    _add(nav, "ask", tr("Ask Grove"), "sparkles", beside=True)
    _add(nav, "models", tr("Models"), "grid", trailing="12", reserve="999")
    _add(nav, "knowledge", tr("Knowledge bases"), "database", trailing="6", reserve="999")
    _add(nav, "deployments", tr("Deployments"), "server", trailing="8", reserve="999")
    _add(nav, "agents", tr("Agents"), "users", trailing=Badge(tr("AI"), tone="accent"))
    _add(nav, "evaluations", tr("Evaluations"), "flask")
    _add(nav, "security", tr("Security & access"), "shield")
    _add(nav, "usage", tr("Usage & billing"), "pie-chart")

    nav.add_section(tr("Spaces"))
    live = Text(tr("/LIVE"), variant="caption", wrap=False, style={"foreground": "success"})
    _add(nav, "production", tr("Production"), _tile("grid", "#f97316"), trailing=live)
    _add(nav, "private", tr("Private cloud · AWS"), _tile("cloud", "#3b82f6"))
    _add(nav, "staging", tr("Staging"), _tile("flask", "#65a30d"))
    _add(nav, "sandbox", tr("Sandbox"), _tile("archive", "#a855f7"))

    ring = ProgressRing(label=tr("GPU hours used"), size="sm")
    ring.setValue(25)
    usage = Text(tr("GPU hours · December"), variant="caption", wrap=False)
    nav.add_footer(Card(
        Row(ring, usage, Spacer(), Text("25%", variant="caption", wrap=False), gap=2, align="center"), padding=2,
    ))
    _add(nav, "docs", tr("Documentation"), "file", footer=True)
    _add(nav, "support", tr("Support"), "help", footer=True)
    _add(nav, "settings", tr("Settings"), "settings", footer=True)
    user = UserCard("Alex Morgan", detail=tr("Platform admin"))
    user.set_menu(_account_menu(user))
    nav.add_footer(user)
    nav.navigate("home")
    return nav


# ---- Fintrack ---------------------------------------------------------------------------------------------------

def fintrack_example() -> NavigationView:
    nav = NavigationView()
    nav.set_sidebar_width(272)
    nav.set_branch_lines(True)
    nav.set_header(Row(
        Avatar("Fintrack", shape="rounded", size="sm", style={"background": "#171717", "foreground": "#ffffff"}),
        Text("fintrack", variant="heading", wrap=False), Spacer(), _collapse_button(nav), gap=2, align="center",
    ))

    _add(nav, "dashboard", tr("Dashboard"), "home")
    _add(nav, "analytics", tr("Analytics"), "pie-chart")

    nav.add_section(tr("Transactions"), collapsible=True)
    _add(nav, "all", tr("All Transactions"), "refresh", disclosure=True)
    _add(nav, "income", tr("Income"), "download", parent="all", trailing="12", reserve="999")
    _add(nav, "expenses", tr("Expenses"), "upload", parent="all", trailing="8", reserve="999")
    _add(nav, "pending", tr("Pending"), "clock", parent="all", trailing="5", reserve="999")
    _add(nav, "bills", tr("Recurring Bills"), "calendar")

    nav.add_section(tr("Accounts"), collapsible=True)
    _add(nav, "cards", tr("Cards & Bank"), _tile("archive", "#262626"))
    nav.set_status("cards", tr("Action needed"))
    _add(nav, "savings", tr("Savings"), _tile("save", "#2563eb"))
    _add(nav, "investments", tr("Investments"), _tile("arrow-up", "#ea580c"))
    _add(nav, "loans", tr("Loans"), _tile("tag", "#16a34a"))

    nav.add_section(tr("Goals"), collapsible=True)
    _add(nav, "goals", tr("Savings Goals"), "star")
    _add(nav, "budgets", tr("Budget Limits"), "sliders")

    _add(nav, "help", tr("Help Center"), "help", footer=True)
    _add(nav, "setting", tr("Setting"), "settings", footer=True)
    user = UserCard("Alex Morgan", detail="alex@example.com")
    user.set_menu(_account_menu(user))
    nav.add_footer(user)
    nav.navigate("dashboard")
    return nav


# ---- Tessera ----------------------------------------------------------------------------------------------------

def tessera_example() -> QWidget:
    rail = NavigationRail(label=tr("Apps"))
    rail.add_widget(Avatar("Tessera", shape="rounded", style={"background": "#0969c3", "foreground": "#ffffff"}))
    for key, label, icon in (
        ("projects", tr("Projects"), "folder"), ("ai", tr("Tessera AI"), "sparkles"),
        ("archive", tr("Archive"), "archive"), ("docs", tr("Docs"), "file"), ("mail", tr("Mail"), "mail"),
    ):
        rail.add_item(key, label, icon=icon)
    rail.add_item("help", tr("Help"), icon="help", footer=True)
    rail.add_item("alerts", tr("Notifications"), icon="bell", footer=True)
    rail.set_status("alerts", tr("New notifications"))
    rail.add_widget(Avatar("Alex Morgan"), footer=True)

    nav = NavigationView()
    nav.set_sidebar_width(264)
    nav.set_branch_lines(True)
    nav.set_header(Column(
        Row(Text(tr("Projects"), variant="heading", wrap=False), Spacer(),
            IconButton("filter", tr("Filter")), _collapse_button(nav), gap=1, align="center"),
        Button(tr("+  New work item"), variant="secondary"), gap=2,
    ))

    _add(nav, "home", tr("Home"), "home")
    _add(nav, "drafts", tr("Drafts"), "file", trailing="3", reserve="999")
    _add(nav, "work", tr("Your work"), "user", trailing="12", reserve="999")
    _add(nav, "stickies", tr("Stickies"), "edit", trailing="3", reserve="999")

    nav.add_section(tr("WORKSPACE"), collapsible=True)
    _add(nav, "projects", tr("Projects"), "folder")
    _add(nav, "more", tr("More"), "more")

    nav.add_section(tr("PROJECTS"), collapsible=True)
    _add(nav, "core", tr("Tessera Core"), "flask", disclosure=True, trailing="3", reserve="99")
    _add(nav, "overview", tr("Overview"), _colored("pie-chart", "#f97316"), parent="core")
    _add(nav, "items", tr("Work items"), _colored("success", "#10b981"), parent="core", trailing="15", reserve="999")
    _add(nav, "cycles", tr("Cycles"), _colored("refresh", "#f43f5e"), parent="core")
    _add(nav, "modules", tr("Modules"), _colored("share", "#3b82f6"), parent="core")
    _add(nav, "views", tr("Views"), _colored("eye", "#10b981"), parent="core")
    _add(nav, "pages", tr("Pages"), _colored("files", "#f43f5e"), parent="core")
    _add(nav, "intake", tr("Intake"), _colored("download", "#3b82f6"), parent="core")

    nav.add_section(tr("TRY"))
    links = ((tr("Connect GitHub"), "link"), (tr("Connect Slack"), "grid"), (tr("Try Tessera AI"), "sparkles"))
    for text, icon in links:
        nav.add_widget(Row(Button(text, variant="ghost", icon=icon), Spacer()))

    bar = ProgressBar(label=tr("Trial used"))
    bar.setValue(32)
    nav.add_footer(Card(
        Row(Text(tr("Ends in 7 days"), wrap=False), Spacer(), Badge(tr("Free")), align="center"),
        bar,
        Row(Text(tr("Local time"), variant="caption", wrap=False), Spacer(), LinkButton(tr("Upgrade")),
            align="center"),
        padding=3,
    ))
    nav.navigate("work")

    example = Row(rail, nav, gap=1)
    example.box().setStretch(1, 1)
    return example
