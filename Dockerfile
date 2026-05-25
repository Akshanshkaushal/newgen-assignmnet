FROM python:3.11-slim

WORKDIR /app

COPY pyproject.toml README.md ./
COPY src ./src
COPY scripts ./scripts

RUN pip install --no-cache-dir -e .

ENV PYTHONPATH=/app/src
EXPOSE 8000

CMD ["uvicorn", "assignment2.main:app", "--host", "0.0.0.0", "--port", "8000"]
