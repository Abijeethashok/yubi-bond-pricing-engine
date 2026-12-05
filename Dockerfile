FROM python:3.12.8-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
COPY examples ./examples
RUN python -m pip install --no-cache-dir --no-deps .
CMD ["bond-engine", "examples/sample_bonds.json"]
