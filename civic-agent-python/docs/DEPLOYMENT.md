# Civic Agent Python - Deployment Guide

## Overview

This guide covers deployment options for the Civic Agent Python application.

## Local Development

### Prerequisites

- Python 3.9+
- PostgreSQL (for conversation history)
- Evolution API instance
- Supabase project
- OpenAI API key

### Setup

1. Clone the repository:
```bash
git clone <repo-url>
cd civic-agent-python
```

2. Create virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or
venv\Scripts\activate  # Windows
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Configure environment variables:
```bash
cp .env.example .env
# Edit .env with your actual values
```

5. Run the application:
```bash
cd src
python app.py
```

The application will be available at `http://localhost:8000`

## Production Deployment

### Docker Deployment

1. Create Dockerfile:
```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY src/ ./src/
COPY config/ ./config/

EXPOSE 8000

CMD ["python", "src/app.py"]
```

2. Build and run:
```bash
docker build -t civic-agent .
docker run -p 8000:8000 --env-file .env civic-agent
```

### Docker Compose

Create `docker-compose.yml`:
```yaml
version: '3.8'

services:
  civic-agent:
    build: .
    ports:
      - "8000:8000"
    environment:
      - EVOLUTION_API_URL=${EVOLUTION_API_URL}
      - EVOLUTION_API_KEY=${EVOLUTION_API_KEY}
      - EVOLUTION_INSTANCE_NAME=${EVOLUTION_INSTANCE_NAME}
      - SUPABASE_URL=${SUPABASE_URL}
      - SUPABASE_KEY=${SUPABASE_KEY}
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - PORT=8000
      - HOST=0.0.0.0
      - DEBUG=false
      - ENVIRONMENT=production
    restart: unless-stopped
    
  postgres:
    image: postgres:15
    environment:
      - POSTGRES_DB=civic_agent
      - POSTGRES_USER=civic_user
      - POSTGRES_PASSWORD=civic_password
    volumes:
      - postgres_data:/var/lib/postgresql/data
    restart: unless-stopped

volumes:
  postgres_data:
```

Run with:
```bash
docker-compose up -d
```

### Cloud Deployment

#### AWS ECS

1. Build and push image to ECR:
```bash
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin <account>.dkr.ecr.us-east-1.amazonaws.com
docker build -t civic-agent .
docker tag civic-agent:latest <account>.dkr.ecr.us-east-1.amazonaws.com/civic-agent:latest
docker push <account>.dkr.ecr.us-east-1.amazonaws.com/civic-agent:latest
```

2. Create ECS task definition and service

#### Google Cloud Run

```bash
gcloud run deploy civic-agent \
  --image gcr.io/PROJECT-ID/civic-agent \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --port 8000 \
  --set-env-vars ENVIRONMENT=production
```

#### Heroku

```bash
heroku create civic-agent-app
heroku config:set EVOLUTION_API_URL=your-url
# Set all other environment variables
git push heroku main
```

## Environment Variables

### Required Variables

```env
# Evolution API
EVOLUTION_API_URL=https://your-evolution-api.com
EVOLUTION_API_KEY=your-api-key
EVOLUTION_INSTANCE_NAME=your-instance

# Supabase
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-supabase-key

# OpenAI
OPENAI_API_KEY=your-openai-key
```

### Optional Variables

```env
# Server
PORT=8000
HOST=0.0.0.0
DEBUG=false
ENVIRONMENT=production

# Database
POSTGRES_URL=postgresql://user:pass@host:5432/db

# Agent Configuration
MAX_CONVERSATION_CONTEXT=15
DEFAULT_WELCOME_POINTS=50
AGENT_RESPONSE_TIMEOUT=30

# Gamification
POINTS_CONSULTATION=5
POINTS_VOTE=10
POINTS_PROPOSAL=30
POINTS_FEEDBACK=15
POINTS_SHARING=20
POINTS_REGISTRATION=50
```

## Webhook Configuration

### Evolution API Webhook Setup

Configure your Evolution API to send webhooks to:
```
https://your-domain.com/webhook/evolution
```

Event types to enable:
- `messages.upsert` - New messages
- `messages.update` - Message status updates

### Webhook Security

For production, implement webhook signature verification:

```python
import hmac
import hashlib

def verify_webhook_signature(payload: bytes, signature: str, secret: str) -> bool:
    expected_signature = hmac.new(
        secret.encode(),
        payload,
        hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(signature, expected_signature)
```

## Monitoring and Logging

### Health Check Endpoints

- `GET /` - Basic health check
- `GET /health` - Detailed health information
- `GET /status/agent` - Agent-specific status

### Logging Configuration

Set log level via environment variable:
```env
LOG_LEVEL=INFO  # DEBUG, INFO, WARNING, ERROR
LOG_FORMAT=json  # json or text
```

### Monitoring Tools

Recommended monitoring stack:
- **Logs**: ELK Stack (Elasticsearch, Logstash, Kibana)
- **Metrics**: Prometheus + Grafana
- **Alerts**: AlertManager
- **APM**: Sentry for error tracking

Example Grafana dashboard metrics:
- Request rate and response time
- Error rate by endpoint
- Active conversations
- Database connection pool status
- Memory and CPU usage

## Performance Optimization

### Caching

Implement Redis for conversation context caching:

```python
import redis

redis_client = redis.Redis(host='localhost', port=6379, db=0)

# Cache conversation context
def store_context(phone_number: str, context: dict):
    redis_client.setex(
        f"context:{phone_number}",
        300,  # 5 minutes TTL
        json.dumps(context)
    )
```

### Database Optimization

1. **Connection Pooling**: Use connection pools for Supabase/PostgreSQL
2. **Indexing**: Ensure proper indexes on frequently queried columns
3. **Query Optimization**: Use efficient queries with proper filtering

### Rate Limiting

Implement rate limiting to protect against abuse:

```python
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter

@app.post("/webhook/evolution")
@limiter.limit("10/minute")  # Max 10 requests per minute per IP
async def evolution_webhook(request: Request):
    # ... webhook logic
```

## Security

### Environment Security

- Use environment variables for all secrets
- Never commit secrets to version control
- Use secret management services (AWS Secrets Manager, etc.)
- Rotate API keys regularly

### API Security

```python
from fastapi.security import HTTPBearer
from fastapi import Depends, HTTPException

security = HTTPBearer()

async def verify_api_key(token: str = Depends(security)):
    if token.credentials != expected_token:
        raise HTTPException(status_code=401, detail="Invalid API key")
```

### Network Security

- Use HTTPS in production
- Implement proper CORS configuration
- Use firewalls to restrict access
- Consider VPN for internal services

## Troubleshooting

### Common Issues

1. **Webhook not receiving messages**
   - Check Evolution API webhook configuration
   - Verify endpoint is accessible from internet
   - Check firewall rules

2. **Database connection errors**
   - Verify Supabase credentials
   - Check network connectivity
   - Review connection pool settings

3. **OpenAI API errors**
   - Verify API key and quota
   - Check rate limits
   - Monitor token usage

### Debug Mode

Enable debug mode for detailed logging:
```env
DEBUG=true
LOG_LEVEL=DEBUG
```

### Log Analysis

Key log patterns to monitor:
- `Error processing webhook` - Webhook processing failures
- `Failed to send message` - Message delivery issues
- `Database error` - Database connectivity problems
- `OpenAI API error` - LLM service issues

## Backup and Recovery

### Database Backup

Supabase provides automatic backups, but consider additional strategies:

1. **Regular exports** of critical data
2. **Point-in-time recovery** setup
3. **Cross-region replication** for high availability

### Application State

- Conversation contexts are ephemeral (stored in memory)
- No application state backup required
- Consider Redis persistence for conversation caching

## Scaling

### Horizontal Scaling

The application is stateless and can be scaled horizontally:

```yaml
# Kubernetes deployment
apiVersion: apps/v1
kind: Deployment
metadata:
  name: civic-agent
spec:
  replicas: 3
  selector:
    matchLabels:
      app: civic-agent
  template:
    metadata:
      labels:
        app: civic-agent
    spec:
      containers:
      - name: civic-agent
        image: civic-agent:latest
        ports:
        - containerPort: 8000
```

### Load Balancing

Use load balancer (ALB, NGINX, etc.) for distributing traffic:

```nginx
upstream civic_agent {
    server civic-agent-1:8000;
    server civic-agent-2:8000;
    server civic-agent-3:8000;
}

server {
    listen 80;
    server_name your-domain.com;
    
    location / {
        proxy_pass http://civic_agent;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

### Auto Scaling

Configure auto-scaling based on metrics:
- CPU usage > 70%
- Memory usage > 80%
- Request queue length > 100
