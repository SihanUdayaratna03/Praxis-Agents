# Praxis dashboard image. Mock provider only: no key is baked in or needed.
FROM python:3.12-slim AS build
COPY --from=ghcr.io/astral-sh/uv:0.11 /uv /usr/local/bin/uv
# Built in /app so the venv's script paths are the same in the final image.
WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
COPY pyproject.toml uv.lock README.md LICENSE ./
COPY praxis ./praxis
RUN uv sync --frozen --no-dev --no-editable

FROM python:3.12-slim
RUN useradd --system --create-home --uid 10001 praxis
WORKDIR /app
COPY --from=build /app/.venv /app/.venv
COPY docs/adr ./docs/adr
COPY docs/dogfood ./docs/dogfood
COPY deploy/praxis/entrypoint.sh /app/entrypoint.sh
ENV PATH="/app/.venv/bin:$PATH" \
    PRAXIS_LLM_PROVIDER=mock \
    PRAXIS_DATA_DIR=/data
RUN mkdir /data && chown praxis /data && chmod +x /app/entrypoint.sh
USER 10001
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/api/docs')"
ENTRYPOINT ["/app/entrypoint.sh"]
