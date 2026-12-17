# Empty unless a trusted wheelhouse is supplied as an additional build context.
FROM scratch AS wheelhouse

FROM python:3.12-slim AS base
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

FROM base AS dependencies
COPY requirements.txt .
RUN --mount=type=bind,from=wheelhouse,target=/wheels \
    if [ -n "$(ls -A /wheels)" ]; then export PIP_NO_INDEX=1; fi; \
    pip install --no-cache-dir --disable-pip-version-check --timeout 90 --find-links=/wheels -r requirements.txt && pip check

FROM dependencies AS tests
COPY requirements-dev.txt .
RUN --mount=type=bind,from=wheelhouse,target=/wheels \
    if [ -n "$(ls -A /wheels)" ]; then export PIP_NO_INDEX=1; fi; \
    pip install --no-cache-dir --disable-pip-version-check --timeout 90 --find-links=/wheels -r requirements-dev.txt && pip check
COPY . .

FROM dependencies AS runtime
COPY . .
EXPOSE 8000
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
