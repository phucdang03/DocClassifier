# Empty unless a trusted wheelhouse is supplied as an additional build context.
FROM scratch AS wheelhouse

FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016 AS base
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends tzdata poppler-utils tesseract-ocr tesseract-ocr-vie && rm -rf /var/lib/apt/lists/*
ENV OMP_THREAD_LIMIT=1

FROM base AS dependencies
COPY requirements.txt .
RUN --mount=type=bind,from=wheelhouse,target=/wheels \
    if [ -n "$(ls -A /wheels)" ]; then export PIP_NO_INDEX=1; fi; \
    pip install --no-cache-dir --disable-pip-version-check --timeout 90 --find-links=/wheels -r requirements.txt && pip check

FROM dependencies AS tests
RUN apt-get update && apt-get install -y --no-install-recommends postgresql-client fonts-dejavu-core && rm -rf /var/lib/apt/lists/*
ENV REQUIRE_VIE_OCR=1
COPY requirements-dev.txt requirements-aws.txt ./
RUN --mount=type=bind,from=wheelhouse,target=/wheels \
    if [ -n "$(ls -A /wheels)" ]; then export PIP_NO_INDEX=1; fi; \
    pip install --no-cache-dir --disable-pip-version-check --timeout 90 --find-links=/wheels -r requirements-dev.txt -r requirements-aws.txt "moto[s3,sns,sqs]==5.2.7" && pip check
COPY . .

FROM dependencies AS production
COPY alembic.ini ./
COPY alembic ./alembic
COPY app ./app
RUN mkdir -p /app/storage && chown 10001:10001 /app/storage
USER 10001:10001
EXPOSE 8000
CMD ["sh", "-ec", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 1 --no-access-log"]

FROM production AS aws
USER root
COPY requirements-aws.txt ./
RUN pip install --no-cache-dir -c requirements.txt -r requirements-aws.txt && pip check
USER 10001:10001

FROM dependencies AS semantic
COPY requirements-e5.txt ./
RUN pip install --no-cache-dir -c requirements.txt -r requirements-e5.txt && pip check
COPY . .

FROM dependencies AS runtime
COPY . .
EXPOSE 8000
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
