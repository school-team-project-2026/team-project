import logging

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import StatementError

from app.db.session import engine


def test_database_engine_hides_parameters() -> None:
    assert engine.hide_parameters is True


def test_database_error_hides_parameters(
    caplog,
) -> None:
    test_engine = create_engine(
        "sqlite://",
        hide_parameters=engine.hide_parameters,
    )

    secret = "test-secret-pkce-verifier"

    try:
        with (
            caplog.at_level(
                logging.INFO,
                logger="sqlalchemy.engine.Engine",
            ),
            test_engine.connect() as connection,
            pytest.raises(StatementError) as exc_info,
        ):
            connection.execute(
                text(
                    "SELECT :token FROM nonexistent_table",
                ),
                {"token": secret},
            )

        assert secret not in str(exc_info.value)
        assert secret not in caplog.text

    finally:
        test_engine.dispose()
