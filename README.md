# Skillet - recipe and meal planner

**Live demo:** https://recipe-meal-planner-4b5g.onrender.com

It runs on Render's free plan, so it sleeps after 15 minutes without visitors and
the first visit after a quiet spell takes about a minute to wake. The free
instance has no persistent disk, so the SQLite database is rebuilt from the seed
data every time it restarts. Treat it as a demo, not as storage.

A Django app for keeping a recipe library, planning a week of meals and turning
that plan into one shopping list.

## What it does

- **Recipes** with cuisine, diet, prep and cook times, servings, an ingredient
  list with quantities and units, and numbered method steps. Search by title or
  ingredient, filter by cuisine and diet.
- **Weekly meal planner**: seven days across breakfast, lunch, dinner and snack.
  Add a recipe to any slot, set the servings you actually need, remove it again.
  Move back and forward between weeks.
- **Shopping list** built from the plan: the same ingredient across several
  recipes is merged into one line, quantities are scaled to the servings you set
  on each meal, and everything is grouped by supermarket aisle with the recipes
  that need it.
- **Django admin** at `/admin/` for bulk editing of recipes and ingredients.

## Stack

Django 5.2, SQLite, server-rendered templates and one plain CSS file. No build
step, no JavaScript framework, no external assets.

## Run it locally

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Then open http://localhost:8000. The seeder loads 30 recipes, a sample week of
meals, and a demo login:

- username `demo`
- password `skillet-demo`

Browsing recipes, the planner and the shopping list works without logging in.
Adding or editing recipes, changing the plan and using the admin needs the login.

## Seed data

`meals/seed_data.py` holds 30 real recipes across Indian, South Indian, Italian,
Chinese, Thai, Japanese, Mexican, Middle Eastern, Mediterranean, European and
breakfast and baking, 283 ingredient rows in total. `python manage.py seed_demo`
is idempotent: it only fills an empty database.

## Tests

```bash
python manage.py test
```

## Deploy

The Dockerfile builds the app, runs migrations, seeds the demo data and starts
gunicorn on the port Render provides. On the free plan the instance sleeps after
15 minutes without traffic, and the disk is ephemeral, so the SQLite database is
rebuilt from the seed on every restart. Treat it as a demo, not as storage.

To run it yourself with Docker:

```bash
docker build -t skillet .
docker run -p 8000:8000 -e PORT=8000 skillet
```
