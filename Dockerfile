FROM python:3.11-slim

WORKDIR /app

COPY pyproject.toml ./
RUN pip install --no-cache-dir fastapi "uvicorn[standard]" sqlalchemy jinja2 python-multipart

COPY . .

ENV VOTEWHEN_HOST=0.0.0.0 \
    VOTEWHEN_PORT=8520 \
    VOTEWHEN_DATA_DIR=/root/.data/votewhen

EXPOSE 8520

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8520"]
