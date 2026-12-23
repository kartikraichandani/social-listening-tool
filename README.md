# Social Listening Tool

**Live demo:** https://social-listening-tool-d0cp.onrender.com (free hosting, so the first load can take about a minute)

A Django dashboard that collects news articles and tweets about Chhattisgarh and turns them into analytics.

## Features

- News and Twitter collection
- Sentiment analysis with TextBlob
- KPI dashboard: issue intensity, spike alerts, district-wise sentiment, share of voice, risk score
- Search and news ranking
- Chatbot over the collected data (Gemini or Groq)

## Tech stack

Python, Django, Django REST Framework, TextBlob, Selenium, SQLite or PostgreSQL, Gunicorn, WhiteNoise

## Run locally

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_data
python manage.py runserver
```

Copy `.env.example` to `.env` to set API keys.

## Deploy

`render.yaml` is a Render blueprint. `seed_data` loads the bundled dataset into an empty database.
