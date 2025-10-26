FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libssl-dev \
    libffi-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt \
    && pip install --no-cache-dir python-jose[cryptography] requests python-keycloak

COPY . .

ENV KEYCLOAK_URL=http://keycloak:8080
ENV KEYCLOAK_REALM=reports-realm
ENV KEYCLOAK_CLIENT_ID=reports-frontend
ENV KEYCLOAK_CLIENT_SECRET=oNwoLQdvJAvRcL89SydqCWCe5ry1jMgq

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
