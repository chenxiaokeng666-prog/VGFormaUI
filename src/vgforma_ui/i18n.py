"""Live language switching helper wrapping QTranslator and QLocale."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QCoreApplication, QEvent, QLocale, QObject, QTranslator, Signal
from PySide6.QtWidgets import QApplication


class TranslationManager(QObject):
    """Install, swap and remove Qt translators at runtime, notifying open windows.

        i18n = TranslationManager.install(app)
        i18n.set_locale(QLocale("fr"), translator=fr_translator)
    """

    language_changed = Signal(QLocale)
    _instance: TranslationManager | None = None

    def __init__(self, app: QApplication) -> None:
        super().__init__(app)
        self._app = app
        self._translator: QTranslator | None = None
        self._locale = QLocale()

    @classmethod
    def install(cls, app: QApplication | None = None) -> TranslationManager:
        app = app or QApplication.instance()  # type: ignore[assignment]
        if not isinstance(app, QApplication):
            raise RuntimeError("create a QApplication before installing TranslationManager")
        if cls._instance is not None and cls._instance._app is app:
            return cls._instance
        manager = cls(app)
        cls._instance = manager
        return manager

    @classmethod
    def instance(cls) -> TranslationManager | None:
        return cls._instance

    def locale(self) -> QLocale:
        return self._locale

    def set_locale(
        self,
        locale: QLocale | str,
        *,
        qm_path: Path | str | None = None,
        translator: QTranslator | None = None,
    ) -> bool:
        """Switch active locale and optional translator live, dispatching LanguageChange events."""
        next_locale = QLocale(locale) if isinstance(locale, str) else locale
        if translator is not None and qm_path is not None:
            raise ValueError("pass either translator or qm_path, not both")

        loaded = translator
        if qm_path is not None:
            qm = QTranslator(self._app)
            if not qm.load(str(qm_path)):
                return False
            loaded = qm

        if self._translator is not None:
            self._app.removeTranslator(self._translator)
            self._translator = None
        if loaded is not None:
            self._app.installTranslator(loaded)
            self._translator = loaded

        self._locale = next_locale
        QLocale.setDefault(next_locale)
        for widget in self._app.topLevelWidgets():
            QCoreApplication.sendEvent(widget, QEvent(QEvent.Type.LanguageChange))
        self.language_changed.emit(next_locale)
        return True

    def clear(self) -> None:
        """Remove any installed translator and restore the system locale."""
        if self._translator is not None:
            self._app.removeTranslator(self._translator)
            self._translator = None
        self._locale = QLocale.system()
        QLocale.setDefault(self._locale)
        for widget in self._app.topLevelWidgets():
            QCoreApplication.sendEvent(widget, QEvent(QEvent.Type.LanguageChange))
        self.language_changed.emit(self._locale)
