FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ src/
COPY pyproject.toml .
COPY wise-rules.yaml .
COPY CONVENTIONS.md .

RUN pip install -e .

EXPOSE 7860

ENTRYPOINT ["wise"]
CMD ["web", "--port", "7860"]
