# --------------------------------------------------------------------------- #
# KRN Meme Scanner — multi-stage Docker image for Google Cloud Run / Docker   #
# --------------------------------------------------------------------------- #

FROM python:3.12-slim AS base

# Non-root user for security
RUN addgroup --system krn && adduser --system --ingroup krn krn

WORKDIR /app

# Install dependencies first (layer cache)
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Copy source
COPY meme_scanner/ ./meme_scanner/
COPY bot.py ./

# Drop to non-root
USER krn

# Cloud Run / Docker: stream logs immediately
ENV PYTHONUNBUFFERED=1

CMD ["python", "bot.py"]
