"""Seed the starter recipe library, the demo login and a sample week.

Idempotent: running it again on a populated database changes nothing, which is
what makes it safe to call from the container's start command.
"""

import datetime

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from meals.ingredients_helper import get_or_create_ingredient
from meals.models import MealPlan, MealPlanEntry, Recipe, RecipeIngredient
from meals.seed_data import DEMO_PLAN, RECIPES

DEMO_USERNAME = "demo"
DEMO_PASSWORD = "skillet-demo"


class Command(BaseCommand):
    help = "Seed the recipe library, demo user and a sample week's meal plan."

    def handle(self, *args, **options):
        self.seed_recipes()
        self.seed_user()
        self.seed_plan()

    def seed_recipes(self):
        if Recipe.objects.exists():
            self.stdout.write(f"Recipes already present ({Recipe.objects.count()}), skipping.")
            return
        for entry in RECIPES:
            recipe = Recipe.objects.create(
                title=entry["title"],
                cuisine=entry["cuisine"],
                diet=entry["diet"],
                description=entry["description"],
                prep_minutes=entry["prep"],
                cook_minutes=entry["cook"],
                servings=entry["servings"],
                steps="\n".join(entry["steps"]),
            )
            for position, (name, quantity, unit, note) in enumerate(entry["ingredients"]):
                RecipeIngredient.objects.create(
                    recipe=recipe,
                    ingredient=get_or_create_ingredient(name),
                    quantity=quantity,
                    unit=unit,
                    note=note,
                    position=position,
                )
        self.stdout.write(self.style.SUCCESS(f"Seeded {len(RECIPES)} recipes."))

    def seed_user(self):
        User = get_user_model()
        if User.objects.filter(username=DEMO_USERNAME).exists():
            self.stdout.write("Demo user already exists, skipping.")
            return
        User.objects.create_user(username=DEMO_USERNAME, password=DEMO_PASSWORD)
        self.stdout.write(self.style.SUCCESS(f"Created demo user '{DEMO_USERNAME}'."))

    def seed_plan(self):
        today = timezone.localdate()
        week_start = today - datetime.timedelta(days=today.weekday())
        if MealPlan.objects.filter(week_start=week_start).exists():
            self.stdout.write("This week's plan already exists, skipping.")
            return
        plan = MealPlan.objects.create(week_start=week_start, note="Sample week")
        created = 0
        for offset, slot, title, servings in DEMO_PLAN:
            recipe = Recipe.objects.filter(title=title).first()
            if recipe is None:
                continue
            MealPlanEntry.objects.create(
                plan=plan,
                date=week_start + datetime.timedelta(days=offset),
                slot=slot,
                recipe=recipe,
                servings=servings,
            )
            created += 1
        self.stdout.write(self.style.SUCCESS(f"Planned {created} meals for the week of {week_start}."))
