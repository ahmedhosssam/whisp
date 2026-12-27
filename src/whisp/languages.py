"""The languages you can dictate in, and the speech model that each one uses."""

from collections.abc import Callable
from dataclasses import dataclass
from functools import partial

from whisp.dictate import (
    DEFAULT_MODEL,
    dictate,
    dictate_qwnecleo_asr,
    download_model,
    download_qwencleo_asr,
    load_model,
    load_qwencleo_asr,
)
from whisp.single_instance import LOCK

CHOICE = LOCK.with_name("language.txt")  # the code of the language used last


@dataclass(frozen=True)
class Language:
    code: str
    name: str  # what the menu calls it
    download: Callable[..., str]  # takes on_progress
    load: Callable[[], object]
    dictate: Callable[..., str]  # takes stop and on_chunk


EGYPTIAN_ARABIC = Language(
    "arz", "Egyptian Arabic", download_qwencleo_asr, load_qwencleo_asr, dictate_qwnecleo_asr
)
ENGLISH = Language(
    "en",
    "English (very fast)",
    partial(download_model, DEFAULT_MODEL),
    partial(load_model, DEFAULT_MODEL),
    dictate,
)
LANGUAGES = (EGYPTIAN_ARABIC, ENGLISH)


def last_used() -> Language:
    """The language Whisp used last, or Egyptian Arabic the first time."""
    code = CHOICE.read_text().strip() if CHOICE.exists() else ""
    return next((language for language in LANGUAGES if language.code == code), EGYPTIAN_ARABIC)


def remember(language: Language) -> None:
    """Start with this language next time."""
    CHOICE.write_text(language.code)
