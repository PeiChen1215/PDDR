FROM python:3.9-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Debian mirror for environments where deb.debian.org is unreachable.
RUN sed -i 's|http://deb.debian.org/debian|https://mirrors.tuna.tsinghua.edu.cn/debian|g; s|http://deb.debian.org/debian-security|https://mirrors.tuna.tsinghua.edu.cn/debian-security|g' /etc/apt/sources.list.d/debian.sources

WORKDIR /app
COPY test_runner.py /app/test_runner.py

RUN apt-get update && \
    apt-get install -y libpq-dev python3-dev gcc && \
    rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir -i https://pypi.tuna.tsinghua.edu.cn/simple \
    jsonlines tqdm requests ldap3 defusedxml database_connection \
    paramiko pyyaml numpy lxml pigar

RUN chmod +x /app/test_runner.py
