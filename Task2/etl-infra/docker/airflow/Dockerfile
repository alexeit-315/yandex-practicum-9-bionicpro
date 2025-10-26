FROM apache/airflow:2.7.1

USER root

# Установка системных зависимостей
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        gcc \
        g++ \
        unixodbc-dev \
        curl \
        && apt-get clean \
        && rm -rf /var/lib/apt/lists/*

USER airflow

# Установка Python зависимостей
COPY requirements.txt /opt/airflow/
RUN pip install --no-cache-dir -r /opt/airflow/requirements.txt