# Stage 1: Build stage for dependencies
FROM python:3.11-slim as builder

WORKDIR /app

# Install build dependencies for libraries like bcrypt
RUN apt-get update && apt-get install -y \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

# Stage 2: Final minimal runtime stage
FROM python:3.11-slim as runner

WORKDIR /app

# Copy system-level or python-level packages
COPY --from=builder /root/.local /root/.local
COPY . .

# Ensure locally installed pip packages are in the PATH
ENV PATH=/root/.local/bin:$PATH
ENV PYTHONUNBUFFERED=1
ENV LOG_LEVEL=INFO

EXPOSE 8501

# Healthcheck to verify Streamlit container health
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
  CMD curl --fail http://localhost:8501/_stcore/health || exit 1

ENTRYPOINT ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
