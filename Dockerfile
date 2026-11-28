FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY tap_scraper ./tap_scraper
RUN pip install --no-cache-dir ".[api]"
EXPOSE 8000
ENTRYPOINT ["tap-scraper"]
CMD ["serve", "--host", "0.0.0.0", "--port", "8000"]
