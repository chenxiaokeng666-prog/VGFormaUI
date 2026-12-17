"""HeroSurface."""
import pytest
from PySide6.QtWidgets import QApplication, QWidget

from vgforma_ui import HeroSurface, ThemeManager


@pytest.fixture
def manager(qapp):
    theme = ThemeManager.install(qapp, preset="mist", mode="light")
    theme.set_reduced_motion(True)
    return theme


@pytest.fixture
def host(manager, qtbot):
    widget = QWidget()
    qtbot.addWidget(widget)
    widget.resize(1200, 700)
    widget.show()
    return widget


def make(host, **kwargs):
    kwargs.setdefault("title", "Search your designs")
    kwargs.setdefault("accent", "designs")
    hero = HeroSurface(parent=host, **kwargs)
    hero.setGeometry(0, 0, 1100, 600)
    hero.show()
    QApplication.processEvents()
    return hero


def test_accent_is_coloured(host):
    hero = make(host)
    assert '<span style="color:#' in hero._title.text() and ">designs</span>" in hero._title.text()


def test_no_accent_no_markup(host):
    assert make(host, accent="")._title.text() == "Search your designs"


def test_the_title_is_escaped(host):
    hero = make(host, title="Rings <b>& bangles</b>", accent="bangles")
    assert "<b>" not in hero._title.text() and "&lt;b&gt;" in hero._title.text()


def test_screen_readers_get_plain_text(host):
    assert make(host)._title.accessibleName() == "Search your designs"


def test_accent_must_be_in_the_title(host):
    with pytest.raises(ValueError, match="does not occur"):
        HeroSurface(title="Search", accent="designs")
    hero = make(host)
    with pytest.raises(ValueError):
        hero.set_title("Find a ring", accent="designs")
    assert hero.title() == "Search your designs"


@pytest.mark.parametrize("width", [0, -5, "760"])
def test_bad_content_width(host, width):
    with pytest.raises(ValueError):
        HeroSurface(content_width=width)


def test_no_title_hides_the_headline(host):
    assert not make(host, title="", accent="")._title.isVisible()


def test_the_column_is_capped_and_centred(host):
    hero = make(host, content_width=500)
    column = hero._title.parentWidget()
    assert column.width() <= 500
    assert abs(column.geometry().center().x() - hero.width() // 2) <= 2


def test_body_goes_under_the_title(host):
    body = QWidget()
    body.setFixedSize(200, 40)
    hero = make(host)
    hero.add(body)
    body.show()
    hero.layout().activate()
    QApplication.processEvents()
    assert body.y() > hero._title.y()


def samples(host, hero):
    image = host.grab().toImage()
    return {image.pixelColor(x, y).name() for x, y in ((550, 90), (60, 40), (550, 580), (1000, 440))}


def test_there_is_a_gradient(host):
    hero = make(host, title="", accent="")
    assert len(samples(host, hero)) > 1


def test_flat_in_high_contrast(host, manager):
    hero = make(host, title="", accent="")
    manager.set_preset("high-contrast")
    QApplication.processEvents()
    assert len(samples(host, hero)) == 1


def test_accent_follows_the_theme(host, manager):
    hero = make(host)
    before = hero._title.text()
    manager.set_mode("dark")
    QApplication.processEvents()
    assert hero._title.text() != before


def test_style(host):
    hero = make(host, title="", accent="", style={"background": "#101020", "fill": "#101020"})
    assert samples(host, hero) == {"#101020"}
