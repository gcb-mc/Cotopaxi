FROM python:3.12-slim

ENV PYTHONNOUSERSITE=1 PYTHONUNBUFFERED=1
WORKDIR /app

COPY pyproject.toml ./
COPY src ./src
RUN pip install --no-cache-dir .

EXPOSE 8088
CMD ["python", "-m", "src.server"]
