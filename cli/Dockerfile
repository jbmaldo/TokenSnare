FROM python:3.13-slim

WORKDIR /app

RUN apt-get update && apt-get install -y \
    curl \
    git \
    unzip \
    golang-go \
    && rm -rf /var/lib/apt/lists/*

RUN curl -fsSL https://get.pulumi.com | sh
ENV PATH="/root/.pulumi/bin:${PATH}"

COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/uv

RUN pulumi plugin install resource aws v7.12.0

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p ./output

ENTRYPOINT ["python3", "/app/tokensnare_cli.py"]
