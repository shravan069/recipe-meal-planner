import datetime
from collections import OrderedDict

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from .forms import IngredientFormSet, RecipeForm
from .ingredients_helper import get_or_create_ingredient
from .models import Ingredient, MealPlan, MealPlanEntry, Recipe, RecipeIngredient

SLOTS = MealPlanEntry.SLOTS
SLOT_KEYS = [key for key, _ in SLOTS]
AISLE_ORDER = [key for key, _ in Ingredient.AISLES]
AISLE_LABELS = dict(Ingredient.AISLES)


def monday_of(value):
    return value - datetime.timedelta(days=value.weekday())


def current_week_start():
    from django.utils import timezone

    return monday_of(timezone.localdate())


def parse_week(value):
    try:
        parsed = datetime.date.fromisoformat(value)
    except (TypeError, ValueError):
        return None
    return monday_of(parsed)


def home(request):
    week_start = current_week_start()
    plan = MealPlan.objects.filter(week_start=week_start).first()
    entries = list(plan.entries.select_related("recipe").order_by("date", "slot")) if plan else []
    stats = {
        "recipes": Recipe.objects.count(),
        "cuisines": Recipe.objects.values("cuisine").distinct().count(),
        "ingredients": Ingredient.objects.count(),
    }
    featured = Recipe.objects.order_by("?")[:6]
    return render(
        request,
        "meals/home.html",
        {
            "stats": stats,
            "plan": plan,
            "week_start": week_start,
            "week_end": week_start + datetime.timedelta(days=6),
            "entries": entries,
            "featured": featured,
        },
    )


def recipe_list(request):
    recipes = Recipe.objects.prefetch_related("ingredients__ingredient")
    query = request.GET.get("q", "").strip()
    cuisine = request.GET.get("cuisine", "").strip()
    diet = request.GET.get("diet", "").strip()
    if query:
        recipes = recipes.filter(title__icontains=query) | recipes.filter(
            cuisine__icontains=query
        ) | recipes.filter(ingredients__ingredient__name__icontains=query)
        recipes = recipes.distinct()
    if cuisine:
        recipes = recipes.filter(cuisine=cuisine)
    if diet:
        recipes = recipes.filter(diet=diet)
    cuisines = (
        Recipe.objects.values_list("cuisine", flat=True).order_by("cuisine").distinct()
    )
    return render(
        request,
        "meals/recipe_list.html",
        {
            "recipes": recipes,
            "cuisines": list(cuisines),
            "query": query,
            "selected_cuisine": cuisine,
            "selected_diet": diet,
            "diets": Recipe.DIET_CHOICES,
            "count": recipes.count(),
        },
    )


def recipe_detail(request, slug):
    recipe = get_object_or_404(
        Recipe.objects.prefetch_related("ingredients__ingredient"), slug=slug
    )
    week_start = current_week_start()
    week_days = [week_start + datetime.timedelta(days=i) for i in range(7)]
    return render(
        request,
        "meals/recipe_detail.html",
        {
            "recipe": recipe,
            "week_days": week_days,
            "slots": SLOTS,
            "week_start": week_start,
        },
    )


def _row_initial(recipe):
    return [
        {
            "ingredient": row.ingredient.name,
            "quantity": row.quantity,
            "unit": row.unit,
            "note": row.note,
        }
        for row in recipe.ingredients.select_related("ingredient")
    ]


def _save_ingredient_rows(recipe, formset):
    recipe.ingredients.all().delete()
    position = 0
    for form in formset:
        data = getattr(form, "cleaned_data", None)
        if not data or data.get("DELETE"):
            continue
        name = (data.get("ingredient") or "").strip()
        if not name:
            continue
        ingredient = get_or_create_ingredient(name)
        quantity = data.get("quantity")
        RecipeIngredient.objects.create(
            recipe=recipe,
            ingredient=ingredient,
            quantity=1 if quantity in (None, 0) else quantity,
            unit=(data.get("unit") or "").strip(),
            note=(data.get("note") or "").strip(),
            position=position,
        )
        position += 1


@login_required
def recipe_create(request):
    if request.method == "POST":
        form = RecipeForm(request.POST)
        formset = IngredientFormSet(request.POST)
        if form.is_valid() and formset.is_valid():
            recipe = form.save()
            _save_ingredient_rows(recipe, formset)
            messages.success(request, f"Saved {recipe.title}.")
            return redirect(recipe.get_absolute_url())
    else:
        form = RecipeForm()
        formset = IngredientFormSet()
    return render(
        request,
        "meals/recipe_form.html",
        {
            "form": form,
            "formset": formset,
            "ingredient_names": Ingredient.objects.values_list("name", flat=True),
            "cuisine_names": Recipe.objects.values_list("cuisine", flat=True).distinct(),
            "mode": "Add a recipe",
        },
    )


@login_required
def recipe_update(request, slug):
    recipe = get_object_or_404(Recipe, slug=slug)
    if request.method == "POST":
        form = RecipeForm(request.POST, instance=recipe)
        formset = IngredientFormSet(request.POST)
        if form.is_valid() and formset.is_valid():
            recipe = form.save()
            _save_ingredient_rows(recipe, formset)
            messages.success(request, f"Updated {recipe.title}.")
            return redirect(recipe.get_absolute_url())
    else:
        form = RecipeForm(instance=recipe)
        formset = IngredientFormSet(initial=_row_initial(recipe))
    return render(
        request,
        "meals/recipe_form.html",
        {
            "form": form,
            "formset": formset,
            "recipe": recipe,
            "ingredient_names": Ingredient.objects.values_list("name", flat=True),
            "cuisine_names": Recipe.objects.values_list("cuisine", flat=True).distinct(),
            "mode": f"Edit {recipe.title}",
        },
    )


@login_required
def recipe_delete(request, slug):
    recipe = get_object_or_404(Recipe, slug=slug)
    if request.method == "POST":
        title = recipe.title
        recipe.delete()
        messages.success(request, f"Deleted {title}.")
        return redirect("recipe_list")
    return render(request, "meals/recipe_confirm_delete.html", {"recipe": recipe})


def plan_week(request, week_start=None):
    parsed = parse_week(week_start) if week_start else current_week_start()
    if parsed is None:
        messages.error(request, "That week could not be read, showing this week instead.")
        return redirect("plan_current")
    plan = MealPlan.objects.filter(week_start=parsed).first()
    from django.utils import timezone

    today = timezone.localdate()
    days = []
    for offset in range(7):
        day = parsed + datetime.timedelta(days=offset)
        cells = []
        for slot_key, slot_label in SLOTS:
            entries = []
            if plan:
                entries = [
                    entry
                    for entry in plan.entries.select_related("recipe").filter(
                        date=day, slot=slot_key
                    )
                ]
            cells.append({"key": slot_key, "label": slot_label, "entries": entries})
        days.append({"date": day, "cells": cells, "is_today": day == today})
    return render(
        request,
        "meals/plan_week.html",
        {
            "plan": plan,
            "week_start": parsed,
            "week_end": parsed + datetime.timedelta(days=6),
            "prev_week": parsed - datetime.timedelta(days=7),
            "next_week": parsed + datetime.timedelta(days=7),
            "days": days,
            "recipes": Recipe.objects.only("id", "title", "servings"),
            "slots": SLOTS,
        },
    )


@login_required
@require_POST
def plan_add_entry(request, week_start):
    parsed = parse_week(week_start) or current_week_start()
    recipe_id = (request.POST.get("recipe") or "").strip()
    if not recipe_id.isdigit():
        messages.error(request, "Pick a recipe from the list to add it to the plan.")
        return redirect("plan_week", week_start=parsed.isoformat())
    recipe = get_object_or_404(Recipe, pk=int(recipe_id))
    day_value = request.POST.get("date") or parsed.isoformat()
    try:
        day = datetime.date.fromisoformat(day_value)
    except ValueError:
        day = parsed
    slot = request.POST.get("slot")
    if slot not in SLOT_KEYS:
        slot = "dinner"
    servings = request.POST.get("servings") or None
    if servings:
        try:
            servings = max(1, min(20, int(servings)))
        except ValueError:
            servings = None
    plan, _ = MealPlan.objects.get_or_create(week_start=parsed)
    MealPlanEntry.objects.create(plan=plan, date=day, slot=slot, recipe=recipe, servings=servings)
    messages.success(request, f"Added {recipe.title} to {day:%a %d %b}, {slot}.")
    return redirect("plan_week", week_start=parsed.isoformat())


@login_required
@require_POST
def plan_delete_entry(request, week_start, entry_id):
    parsed = parse_week(week_start) or current_week_start()
    entry = get_object_or_404(MealPlanEntry, pk=entry_id, plan__week_start=parsed)
    entry.delete()
    messages.success(request, "Removed from the plan.")
    return redirect("plan_week", week_start=parsed.isoformat())


@login_required
@require_POST
def plan_clear(request, week_start):
    parsed = parse_week(week_start) or current_week_start()
    plan = MealPlan.objects.filter(week_start=parsed).first()
    if plan:
        plan.entries.all().delete()
        messages.success(request, "Cleared this week's plan.")
    return redirect("plan_week", week_start=parsed.isoformat())


def shopping_list(request, week_start=None):
    parsed = parse_week(week_start) if week_start else current_week_start()
    if parsed is None:
        return redirect("shopping_list_current")
    plan = MealPlan.objects.filter(week_start=parsed).first()
    entries = list(plan.entries.select_related("recipe").order_by("date", "slot")) if plan else []

    totals = OrderedDict()
    for entry in entries:
        scale = entry.scale
        for row in entry.recipe.ingredients.select_related("ingredient"):
            key = (row.ingredient.name.lower(), row.unit.lower())
            item = totals.get(key)
            if item is None:
                item = {
                    "name": row.ingredient.name,
                    "unit": row.unit,
                    "aisle": row.ingredient.aisle,
                    "quantity": 0.0,
                    "notes": set(),
                    "recipes": set(),
                }
                totals[key] = item
            item["quantity"] += row.quantity * scale
            if row.note:
                item["notes"].add(row.note)
            item["recipes"].add(entry.recipe.title)

    grouped = OrderedDict((aisle, []) for aisle in AISLE_ORDER)
    for item in totals.values():
        item["quantity"] = round(item["quantity"], 2)
        item["quantity_display"] = f"{item['quantity']:g}"
        item["notes"] = ", ".join(sorted(item["notes"]))
        item["recipes"] = sorted(item["recipes"])
        grouped.setdefault(item["aisle"], []).append(item)
    for aisle in grouped:
        grouped[aisle].sort(key=lambda row: row["name"].lower())
    groups = [
        {"aisle": aisle, "label": AISLE_LABELS.get(aisle, aisle.title()), "rows": rows}
        for aisle, rows in grouped.items()
        if rows
    ]

    return render(
        request,
        "meals/shopping_list.html",
        {
            "plan": plan,
            "entries": entries,
            "week_start": parsed,
            "week_end": parsed + datetime.timedelta(days=6),
            "groups": groups,
            "item_count": len(totals),
            "prev_week": parsed - datetime.timedelta(days=7),
            "next_week": parsed + datetime.timedelta(days=7),
        },
    )
