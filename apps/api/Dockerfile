FROM python:3.13-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY apps/api/requirements*.txt .
RUN pip install --no-cache-dir -r requirements*.txt

# Copy application code
COPY apps/api/src/ /app/src/

# Expose the application port
EXPOSE 8000

# Environment configuration
ENV PYTHONUNBUFFERED=1

# Start the application
CMD ["uvicorn", "enterprise_platform.main:app", "--host", "0.0.0.0", "--port", "8000"]