# BangBang_Offline — local Docker image (Linux container).
#
# Local Windows development keeps using the portable launcher; this image is an
# isolated local deployment path so the game can run with one command.
FROM python:3.13-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONUTF8=1

WORKDIR /app

COPY server/ ./server/
COPY deploy/ ./deploy/
COPY www/ ./www/
COPY data/bangbang.sqlite3 ./data/bangbang.sqlite3

RUN chmod +x deploy/entrypoint.sh \
    && python -c "import sqlite3; print('bundled sqlite', sqlite3.sqlite_version)"

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=5s --start-period=90s --retries=3 \
    CMD python -c "import os,urllib.request; port=os.environ.get('PORT','8080'); urllib.request.urlopen('http://127.0.0.1:%s/health' % port, timeout=4)"

ENTRYPOINT ["/app/deploy/entrypoint.sh"]
