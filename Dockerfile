FROM python:3.14-slim
WORKDIR /kodee
RUN apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends ca-certificates tzdata \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --uid 10001 kodee
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY __init__.py config.py main.py gunicorn.conf.py ./
COPY bot/ ./bot/
COPY db/ ./db/
COPY web/ ./web/
RUN mkdir -p logs certificates instance /var/data/productImgs \
    && chown -R kodee:kodee logs certificates instance /var/data
ENV FLASK_APP=main.py PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    PRODUCT_IMAGES_DIR=/var/data/productImgs
USER kodee
CMD ["/bin/sh", "-c", "python -m flask --app main prepare-price-reports && exec gunicorn -c gunicorn.conf.py main:app"]
