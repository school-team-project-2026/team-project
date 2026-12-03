import base64
import re

from app.core.tokens import generate_token, hash_token


def test_generated_token_has_expected_length() -> None:
    token = generate_token()

    assert len(token) == 43


def test_generated_token_is_url_safe() -> None:
    token = generate_token()

    assert re.fullmatch(r"[A-Za-z0-9_-]{43}", token)


def test_generated_token_contains_32_bytes() -> None:
    token = generate_token()

    decoded = base64.urlsafe_b64decode(token + "=")

    assert len(decoded) == 32


def test_generated_tokens_are_distinct_in_sample() -> None:
    tokens = {generate_token() for _ in range(100)}

    assert len(tokens) == 100


def test_token_hash_has_expected_format() -> None:
    token_hash = hash_token(generate_token())

    assert re.fullmatch(r"[0-9a-f]{64}", token_hash)


def test_same_token_produces_same_hash() -> None:
    token = generate_token()

    assert hash_token(token) == hash_token(token)


def test_different_tokens_produce_different_hashes() -> None:
    assert hash_token("token-a") != hash_token("token-b")


def test_token_hash_matches_known_sha256_value() -> None:
    assert hash_token("abc") == (
        "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    )
