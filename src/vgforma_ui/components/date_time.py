"""Calendar, DatePicker and TimePicker with QLocale formatting."""
from __future__ import annotations

from PySide6.QtCore import QDate, QLocale, QTime, Signal
from PySide6.QtWidgets import QCalendarWidget, QHBoxLayout, QWidget

from vgforma_ui.components._base import check_choice, set_props, themed
from vgforma_ui.components._popup import PopupSurface
from vgforma_ui.components.button import Button
from vgforma_ui.components.combo_box import ComboBox
from vgforma_ui.theme.tokens import SIZES, ThemeSnapshot


class Calendar(QWidget):
    """Month calendar grid with min/max bounds and locale-aware labels.

        cal = Calendar()
        cal.date_changed.connect(on_date)
    """

    date_changed = Signal(QDate)

    def __init__(
        self,
        date: QDate | None = None,
        parent: QWidget | None = None,
        *,
        minimum: QDate | None = None,
        maximum: QDate | None = None,
        locale: QLocale | None = None,
    ) -> None:
        super().__init__(parent)
        set_props(self, vgf="calendar")
        self._widget = QCalendarWidget(self)
        self._widget.setGridVisible(False)
        self._widget.setVerticalHeaderFormat(QCalendarWidget.VerticalHeaderFormat.NoVerticalHeader)
        if locale is not None:
            self._widget.setLocale(locale)
        if minimum is not None:
            self._widget.setMinimumDate(minimum)
        if maximum is not None:
            self._widget.setMaximumDate(maximum)
        if date is not None and date.isValid():
            self._widget.setSelectedDate(date)
        self._widget.clicked.connect(self.date_changed)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._widget)
        self._apply_theme(themed(self))

    def selected_date(self) -> QDate:
        return self._widget.selectedDate()

    def set_selected_date(self, date: QDate) -> None:
        """Set the selected date programmatically without emitting :attr:`date_changed`."""
        if not date.isValid():
            raise ValueError("date must be a valid QDate")
        self._widget.setSelectedDate(date)

    def set_range(self, minimum: QDate | None, maximum: QDate | None) -> None:
        if minimum is not None:
            self._widget.setMinimumDate(minimum)
        if maximum is not None:
            self._widget.setMaximumDate(maximum)

    def _apply_theme(self, _theme: ThemeSnapshot) -> None:
        self.update()


class DatePicker(QWidget):
    """Button displaying a locale-formatted date that opens a Calendar popup.

        picker = DatePicker()
        picker.date_changed.connect(apply_date)
    """

    date_changed = Signal(QDate)

    def __init__(
        self,
        date: QDate | None = None,
        parent: QWidget | None = None,
        *,
        minimum: QDate | None = None,
        maximum: QDate | None = None,
        locale: QLocale | None = None,
        size: str = "md",
    ) -> None:
        super().__init__(parent)
        self._size = check_choice("size", size, SIZES)
        self._locale = locale or QLocale()
        self._date = date if date is not None and date.isValid() else QDate.currentDate()
        set_props(self, vgf="date-picker")

        self._button = Button(
            self._format(self._date), variant="outline", size=self._size, icon="calendar", parent=self,
        )
        self._button.clicked.connect(self._open_popup)
        self.setFocusProxy(self._button)

        self._popup = PopupSurface(self)
        self._calendar = Calendar(self._date, self._popup, minimum=minimum, maximum=maximum, locale=self._locale)
        self._calendar.date_changed.connect(self._picked)
        self._popup.content_layout().setContentsMargins(6, 6, 6, 6)
        self._popup.content_layout().addWidget(self._calendar)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._button)

    def date(self) -> QDate:
        return self._date

    def set_date(self, date: QDate) -> None:
        """Set the date programmatically without emitting :attr:`date_changed`."""
        if not date.isValid():
            raise ValueError("date must be a valid QDate")
        self._date = date
        self._calendar.set_selected_date(date)
        self._button.setText(self._format(date))

    def _format(self, date: QDate) -> str:
        return self._locale.toString(date, QLocale.FormatType.ShortFormat)

    def _open_popup(self) -> None:
        self._calendar.set_selected_date(self._date)
        self._popup.open_for(self._button)

    def _picked(self, date: QDate) -> None:
        changed = date != self._date
        self._date = date
        self._button.setText(self._format(date))
        self._popup.hide()
        if changed:
            self.date_changed.emit(date)


class TimePicker(QWidget):
    """Hour and minute selector using ComboBoxes with 12h/24h locale support.

        picker = TimePicker(QTime(9, 30), minute_step=15)
        picker.time_changed.connect(apply_time)
    """

    time_changed = Signal(QTime)

    def __init__(
        self,
        time: QTime | None = None,
        parent: QWidget | None = None,
        *,
        minute_step: int = 1,
        use_24h: bool = True,
        size: str = "md",
    ) -> None:
        if not 1 <= minute_step <= 30:
            raise ValueError("minute_step must be between 1 and 30")
        super().__init__(parent)
        self._size = check_choice("size", size, SIZES)
        self._step = int(minute_step)
        self._use_24h = use_24h
        self._time = time if time is not None and time.isValid() else QTime(9, 0)
        set_props(self, vgf="time-picker")

        hours = [f"{h:02d}" for h in range(24)] if use_24h else [f"{h}" for h in range(1, 13)]
        minutes = [f"{m:02d}" for m in range(0, 60, self._step)]
        self._hour = ComboBox(self.tr("Hour"), hours, self)
        self._minute = ComboBox(self.tr("Minute"), minutes, self)

        self._period: ComboBox | None = None
        if not use_24h:
            self._period = ComboBox(self.tr("AM/PM"), ("AM", "PM"), self)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        layout.addWidget(self._hour)
        layout.addWidget(self._minute)
        if self._period is not None:
            layout.addWidget(self._period)

        self._sync_controls()
        self._hour.currentIndexChanged.connect(self._user_changed)
        self._minute.currentIndexChanged.connect(self._user_changed)
        if self._period is not None:
            self._period.currentIndexChanged.connect(self._user_changed)

    def time(self) -> QTime:
        return self._time

    def set_time(self, time: QTime) -> None:
        """Set the time programmatically without emitting :attr:`time_changed`."""
        if not time.isValid():
            raise ValueError("time must be a valid QTime")
        self._time = time
        self._sync_controls()

    def _sync_controls(self) -> None:
        combos = [self._hour, self._minute] + ([self._period] if self._period else [])
        for c in combos:
            c.blockSignals(True)
        try:
            h = self._time.hour()
            if self._use_24h:
                self._hour.setCurrentIndex(h)
            else:
                pm = h >= 12
                h12 = h % 12 or 12
                self._hour.setCurrentIndex(h12 - 1)
                if self._period is not None:
                    self._period.setCurrentIndex(1 if pm else 0)
            m_idx = min(self._minute.count() - 1, round(self._time.minute() / self._step))
            self._minute.setCurrentIndex(max(0, m_idx))
        finally:
            for c in combos:
                c.blockSignals(False)

    def _user_changed(self) -> None:
        if self._use_24h:
            hour = max(0, self._hour.currentIndex())
        else:
            h12 = max(1, self._hour.currentIndex() + 1)
            pm = self._period is not None and self._period.currentIndex() == 1
            hour = (h12 % 12) + (12 if pm else 0)
        minute = max(0, self._minute.currentIndex()) * self._step
        candidate = QTime(hour, minute)
        if candidate != self._time:
            self._time = candidate
            self.time_changed.emit(candidate)
