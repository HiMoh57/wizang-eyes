FROM python:3.12-slim

WORKDIR /app

# Install system dependencies for Playwright Chromium
RUN apt-get update && apt-get install -y \\
    libnss3 \\
    libatk1.0-0 \\
    libatk-bridge2.0-0 \\
    libcups2 \\
    libdrm2 \\
    libxkbcommon0 \\
    libxcomposite1 \\
    libxdamage1 \\
    libxfixes3 \\
    libxrandr2 \\
    libgbm1 \\
    libasound2 \\
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY api/requirements.txt /app/api/
RUN pip install --no-cache-dir -r api/requirements.txt

# Install Playwright Chromium with dependencies
RUN playwright install chromium --with-deps

# Copy application directories
COPY terazap_eyes/ /app/terazap_eyes/
COPY api/ /app/api/

# Set environment defaults
ENV EYES_HOST=0.0.0.0 \\
    EYES_PORT=8000 \\
    EYES_POOL_SIZE=3

EXPOSE 8000

# Healthcheck
HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \\
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"

# Run Uvicorn
CMD ["python", "-m", "uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
