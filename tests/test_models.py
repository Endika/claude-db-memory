import re

import pytest

from claude_db_memory.models import now_iso, validate_type


def test_now_iso_is_utc_with_seconds_precision():
    assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\+00:00", now_iso())


def test_validate_type_error_lists_valid_types():
    with pytest.raises(ValueError) as exc:
        validate_type("zzz")
    assert str(exc.value) == (
        "Invalid memory type 'zzz': must be one of "
        "['feedback', 'note', 'project', 'reference', 'user']"
    )
