FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.11.19 /uv /bin/uv

ENV PYTHONNOUSERSITE=1 PYTHONUNBUFFERED=1 UV_PYTHON_DOWNLOADS=never UV_NO_CACHE=1
WORKDIR /app

COPY pyproject.toml uv.lock .python-version ./
COPY camps/camp-1/agent-definition/pyproject.toml ./camps/camp-1/agent-definition/pyproject.toml
COPY camps/camp-1/agent-definition/src ./camps/camp-1/agent-definition/src
RUN uv lock --check && uv sync --locked --package bank-assistant --no-default-groups --no-editable

ENV PATH="/app/.venv/bin:$PATH"

EXPOSE 8088
CMD ["python", "-m", "src.server"]
