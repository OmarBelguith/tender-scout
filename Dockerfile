FROM python:3.12-slim

# Editable install keeps profiles/ and skills/ next to the package, where the code reads them.
# Non-root user; the server only needs to read its own files and write traces.
RUN useradd --create-home --uid 10001 scout
WORKDIR /app
COPY pyproject.toml README.md ./
COPY tender_scout ./tender_scout
COPY profiles ./profiles
COPY skills ./skills
RUN pip install --no-cache-dir -e . && mkdir -p /data && chown scout /data

USER scout
ENV TENDER_SCOUT_TRANSPORT=http \
    PORT=8000 \
    TENDER_SCOUT_TRACE=/data/traces.jsonl
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD python -c "import socket; socket.create_connection(('127.0.0.1', 8000), 3)"
CMD ["tender-scout-mcp"]
