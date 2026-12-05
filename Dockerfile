# Smart Alzheimer's Patient Care System — Django API image.
#
# Multi-stage: dlib (face recognition) needs CMake + a C++ compiler, so it
# is compiled in the builder stage; the runtime stage ships only the
# compiled libraries, keeping the image small enough for the free tier.
# The image is built by GitHub Actions (free runner, 2 vCPU / 7 GB RAM) —
# do NOT build it on the t3.micro itself, the dlib compile needs the RAM.
#
# Run with a .env file on the server (never bake secrets into the image):
#   docker compose up -d

# ---------- Stage 1: build wheels (incl. dlib) ----------
FROM python:3.12-slim AS builder

RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential \
        cmake \
        libopenblas-dev \
        liblapack-dev \
    && rm -rf /var/lib/apt/lists/*

ENV VIRTUAL_ENV=/opt/venv \
    PATH=/opt/venv/bin:$PATH \
    PIP_NO_CACHE_DIR=1
RUN python -m venv /opt/venv

WORKDIR /app
COPY requirements.txt .
# setuptools first: face-recognition-models imports pkg_resources, which
# setuptools removed in v82 — the pinned 80.9.0 must be in place before
# the rest of requirements installs.
RUN pip install --upgrade pip "setuptools==80.9.0" \
    && pip install -r requirements.txt

# ---------- Stage 2: runtime ----------
FROM python:3.12-slim AS runtime

# Runtime libs for the compiled dlib/OpenBLAS (+ curl for healthchecks).
RUN apt-get update && apt-get install -y --no-install-recommends \
        curl \
        libgfortran5 \
        liblapack3 \
        libopenblas0 \
    && rm -rf /var/lib/apt/lists/*

ENV VIRTUAL_ENV=/opt/venv \
    PATH=/opt/venv/bin:$PATH \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
COPY --from=builder /opt/venv /opt/venv

WORKDIR /app
COPY manage.py .
COPY config/ ./config/
COPY core/ ./core/

RUN useradd --create-home app \
    && mkdir -p /app/media /app/staticfiles \
    && chown -R app:app /app
USER app

# Admin static files, collected at build time (needs no live database).
RUN DATABASE_URL=sqlite:////tmp/build.sqlite3 \
    python manage.py collectstatic --noinput

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=40s --retries=3 \
    CMD curl -fsS http://127.0.0.1:8000/ || exit 1

# 1 worker: dlib's models take ~200-400 MB per worker once loaded, and
# a 1 GB t3.micro OOM-killed a worker with 2 (seen live 2026-12-05).
# 120s timeout covers the first slow face-recognition call
# (dlib loads its models on first use).
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "1", "--timeout", "120"]
