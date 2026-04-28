FROM python:3.12-slim

WORKDIR /app

# Install dependencies first (layer cached unless requirements.txt changes)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy source
COPY . .

# Dagster writes run storage, logs, and compute logs here.
# Set DAGSTER_HOME so both dagster dev sub-processes agree on the location.
ENV DAGSTER_HOME=/app

EXPOSE 3000

# dagster dev runs the webserver + daemon in a single process — ideal for development.
CMD ["dagster", "dev", "-f", "src/pipeline/definitions.py", "--host", "0.0.0.0", "--port", "3000"]
