FROM python:3.11-slim

WORKDIR /app

RUN pip install --no-cache-dir poetry

COPY pyproject.toml pyproject.toml
RUN poetry export -f requirements.txt --without-hashes --without-interpolation > requirements.txt || \
    pip install -e .

COPY . .

ENV PYTHONPATH=/app
ENV OLLAMA_BASE_URL=http://ollama:11434
ENV LOG_LEVEL=INFO

EXPOSE 8000

CMD ["python", "-m", "agents.main"]