import locale
from datetime import datetime

import pytest

from kids_planner import prompts
from kids_planner.prompts import RULES, build_instructions, format_date_es

ENGLISH_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday",
                 "January", "February", "March", "April", "May", "June", "July", "August",
                 "September", "October", "November", "December"]


def test_format_date_es_thursday_november():
    assert format_date_es(datetime(2026, 11, 26)) == "jueves 26 de noviembre de 2026"


def test_format_date_es_sunday_without_zero_padding():
    assert format_date_es(datetime(2026, 12, 6)) == "domingo 6 de diciembre de 2026"


def test_format_date_es_wednesday_march():
    assert format_date_es(datetime(2026, 3, 4)) == "miércoles 4 de marzo de 2026"


def test_format_date_es_saturday():
    assert format_date_es(datetime(2026, 11, 28)) == "sábado 28 de noviembre de 2026"


@pytest.mark.parametrize("locale_name", ["C", "en_US.UTF-8", "es_ES.UTF-8"])
def test_format_date_es_ignores_process_locale(locale_name):
    try:
        previous = locale.setlocale(locale.LC_TIME)
        locale.setlocale(locale.LC_TIME, locale_name)
    except locale.Error:
        pytest.skip(f"locale {locale_name} no disponible")
    try:
        result = format_date_es(datetime(2026, 11, 26))
    finally:
        locale.setlocale(locale.LC_TIME, previous)
    assert result == "jueves 26 de noviembre de 2026"
    assert not any(name in result for name in ENGLISH_NAMES)


def test_build_instructions_contains_date_and_rules():
    text = build_instructions(now=datetime(2026, 11, 26))
    assert "Hoy es jueves 26 de noviembre de 2026" in text
    assert RULES in text


def test_build_instructions_changes_with_date():
    first = build_instructions(now=datetime(2026, 11, 26))
    second = build_instructions(now=datetime(2026, 12, 3))
    assert first != second
    assert "Hoy es jueves 3 de diciembre de 2026" in second


def test_build_instructions_defaults_to_current_date(monkeypatch):
    class FakeDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 11, 26, 10, 0, tzinfo=tz)

    monkeypatch.setattr(prompts, "datetime", FakeDatetime)
    assert "Hoy es jueves 26 de noviembre de 2026" in build_instructions()
