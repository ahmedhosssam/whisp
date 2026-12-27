"""The Language submenu: switches between the languages, and downloads their models when needed."""

import threading
from functools import partial
from typing import TYPE_CHECKING

import rumps
from AppKit import NSFont, NSFontWeightRegular
from PyObjCTools import AppHelper

from whisp.download_icon import DownloadIcon
from whisp.languages import LANGUAGES, Language, remember
from whisp.log import log_errors, logger

if TYPE_CHECKING:
    from whisp.menu_bar import Dictation


class LanguageMenu:
    """Has a check mark on the language in use.

    Choosing another one leaves that language working until the new one is ready.
    """

    def __init__(self, app: rumps.App, dictation: "Dictation") -> None:
        self._app = app
        self._dictation = dictation
        self._icon = DownloadIcon()
        self._wanted: Language | None = None  # the last one chosen
        self._loading: dict[Language, int | None] = {}  # with the percentage while downloading
        self._ready: set[Language] = set()
        self._failed: set[Language] = set()
        self._items = {
            language: rumps.MenuItem(language.name, callback=partial(self._on_click, language))
            for language in LANGUAGES
        }
        self._submenu = rumps.MenuItem("Language")
        app.menu = [(self._submenu, list(self._items.values())), rumps.separator]

    def choose(self, language: Language) -> None:
        """Switch to this language, now or as soon as its model is ready."""
        self._wanted = language
        self._failed.discard(language)
        if language in self._ready:
            self._use(language)
        elif language not in self._loading:
            self._loading[language] = None
            # So the menu bar doesn't freeze meanwhile.
            threading.Thread(target=self._load, args=(language,), daemon=True).start()
        self._show()

    def _on_click(self, language: Language, _) -> None:
        logger.info("Chose %s", language.name)
        self.choose(language)

    def _use(self, language: Language) -> None:
        if language is not self._dictation.language:
            self._dictation.use(language)
            remember(language)

    def _load(self, language: Language) -> None:
        try:
            language.download(on_progress=partial(AppHelper.callAfter, self._on_progress, language))
            language.load()
        except Exception:
            logger.exception("Couldn't get the model for %s", language.name)
            AppHelper.callAfter(self._on_failed, language)
        else:
            AppHelper.callAfter(self._on_loaded, language)

    @log_errors
    def _on_progress(self, language: Language, percent: int) -> None:
        if self._loading[language] is None:
            logger.info("Downloading the model for %s", language.name)
        self._loading[language] = percent
        self._show()

    @log_errors
    def _on_loaded(self, language: Language) -> None:
        del self._loading[language]
        self._ready.add(language)
        # If you chose another one meanwhile, this one still beats having none.
        if language is self._wanted or not self._dictation.language:
            self._use(language)
        self._show()

    @log_errors
    def _on_failed(self, language: Language) -> None:
        del self._loading[language]
        self._failed.add(language)
        self._show()

    def _show(self) -> None:
        """Make the menu and the menu bar icon match what's going on."""
        for language, item in self._items.items():
            percent = self._loading.get(language)
            note = ""
            if percent is not None:
                note = f" – downloading, {percent}%"
            elif language in self._failed:
                note = " – download failed, click to try again"
            item.title = language.name + note
            item.state = language is self._dictation.language
        if self._dictation.language:
            self._submenu.title = f"Language: {self._dictation.language.name}"

        # The icon is about the language you're waiting for.
        percent = self._loading.get(self._wanted)
        if percent is not None:
            button = self._app._nsapp.nsstatusitem.button()  # rumps has no other way to reach it
            # Digits of equal width, so the icons beside it don't shake as it counts.
            button.setFont_(NSFont.monospacedDigitSystemFontOfSize_weight_(0, NSFontWeightRegular))
            self._icon.start(button)
            self._app.title = f"{percent}%"
        else:
            self._icon.stop()
            if self._wanted in self._loading:
                self._app.title = "…"
            else:
                self._app.title = "!" if self._wanted in self._failed else None
