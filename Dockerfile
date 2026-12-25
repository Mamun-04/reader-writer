FROM python:3.12-slim

WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir .

COPY data ./data
COPY results ./results

RUN useradd --create-home reader && chown -R reader /app/results
USER reader

# Scores saved readings by default, so it runs without an API key.
ENTRYPOINT ["report-reader"]
CMD ["evaluate", "--offline"]
