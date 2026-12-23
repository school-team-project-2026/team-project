# syntax=docker/dockerfile:1

FROM ghcr.io/astral-sh/uv:0.11.32 AS uv

# Common base
FROM python:3.13-slim-trixie AS base

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /opt/hobbix/backend

RUN apt-get update \
    && apt-get install -y --no-install-recommends --only-upgrade \
        openssl \
        libssl3t64 \
        libc6 \
        libc-bin \
    && apt-get install -y --no-install-recommends \
        ca-certificates \
        libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# Dependency builder
FROM base AS builder

COPY --from=uv /uv /bin/uv

ENV UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never

COPY pyproject.toml uv.lock ./

RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --no-install-project

# Runtime image
FROM base AS runtime

RUN /usr/local/bin/python -m pip uninstall --yes pip \
    && rm -rf /usr/local/lib/python3.13/ensurepip

COPY --from=builder \
    /opt/hobbix/backend/.venv \
    /opt/hobbix/backend/.venv

COPY app ./app
COPY alembic ./alembic
COPY alembic.ini ./
COPY scripts ./scripts

RUN useradd \
        --create-home \
        --uid 10001 \
        --shell /usr/sbin/nologin \
        hobbix \
    && mkdir -p /home/hobbix/.cache/huggingface \
    && chown -R hobbix:hobbix /home/hobbix/.cache

ENV PATH="/opt/hobbix/backend/.venv/bin:${PATH}" \
    HF_HOME="/home/hobbix/.cache/huggingface" \
    OMP_NUM_THREADS=1 \
    MKL_NUM_THREADS=1 \
    TOKENIZERS_PARALLELISM=false

USER hobbix

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]