import logging

import pytest
from uvicorn.logging import AccessFormatter

from app.core.access_logging import (
    UvicornAccessQueryFilter,
    configure_access_logging,
)


def make_access_record(path: str) -> logging.LogRecord:
    return logging.LogRecord(
        name="uvicorn.access",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg='%s - "%s %s HTTP/%s" %d',
        args=(
            "127.0.0.1:50000",
            "GET",
            path,
            "1.1",
            303,
        ),
        exc_info=None,
    )


@pytest.mark.parametrize(
    ("original", "expected"),
    [
        (
            "/auth/google/callback?code=test-secret-code&state=test-secret-state",
            "/auth/google/callback",
        ),
        (
            "/recommendations?query=test-secret-value",
            "/recommendations",
        ),
        (
            "/health",
            "/health",
        ),
    ],
)
def test_access_log_removes_query(
    original: str,
    expected: str,
) -> None:
    record = make_access_record(original)

    access_filter = UvicornAccessQueryFilter()

    assert access_filter.filter(record) is True

    formatter = AccessFormatter(
        fmt="%(request_line)s %(status_code)s",
        use_colors=False,
    )

    output = formatter.format(record)

    assert f"GET {expected} HTTP/1.1" in output
    assert "303" in output

    assert "test-secret-code" not in output
    assert "test-secret-state" not in output
    assert "test-secret-value" not in output


def test_access_log_rejects_unknown_format() -> None:
    record = logging.LogRecord(
        name="uvicorn.access",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="Unexpected format: test-secret-code",
        args=(),
        exc_info=None,
    )

    access_filter = UvicornAccessQueryFilter()

    assert access_filter.filter(record) is False


def test_access_logging_configuration_is_idempotent() -> None:
    configure_access_logging()
    configure_access_logging()

    logger = logging.getLogger("uvicorn.access")

    filters = [
        item for item in logger.filters if isinstance(item, UvicornAccessQueryFilter)
    ]

    assert len(filters) == 1
