# Inventory API Platform

Flask REST API for products, customers and orders on PostgreSQL.
(README is expanded on Day 2 and Day 4.)

## Run locally

```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
docker run -d --name pg -e POSTGRES_USER=inventory -e POSTGRES_PASSWORD=inventory \
  -e POSTGRES_DB=inventory -p 5432:5432 postgres:16
python run.py
```
