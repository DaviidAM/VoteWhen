FROM python:3.11-slim

WORKDIR /app

COPY pyproject.toml ./
RUN pip install --no-cache-dir fastapi "uvicorn[standard]" sqlalchemy jinja2 python-multipart

COPY . .

ENV QUEDADAS_HOST=0.0.0.0 \
    QUEDADAS_PORT=8520 \
    QUEDADAS_DATA_DIR=/root/.data/quedadas

EXPOSE 8520

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8520"]
