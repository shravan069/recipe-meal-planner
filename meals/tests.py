import datetime

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .ingredients_helper import guess_aisle
from .models import Ingredient, MealPlan, MealPlanEntry, Recipe, RecipeIngredient


def make_recipe(title, servings=2, ingredients=(), cuisine="Test", steps="Do the thing."):
    recipe = Recipe.objects.create(
        title=title,
        cuisine=cuisine,
        diet="veg",
        prep_minutes=10,
        cook_minutes=10,
        servings=servings,
        steps=steps,
    )
    for position, (name, quantity, unit) in enumerate(ingredients):
        ingredient, _ = Ingredient.objects.get_or_create(name=name, defaults={"aisle": guess_aisle(name)})
        RecipeIngredient.objects.create(
            recipe=recipe, ingredient=ingredient, quantity=quantity, unit=unit, position=position
        )
    return recipe


class PublicPagesTests(TestCase):
    def setUp(self):
        self.recipe = make_recipe("Test Paneer Dish", ingredients=[("Paneer", 200, "g")])

    def test_home_loads(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Skillet")

    def test_recipe_list_and_detail(self):
        response = self.client.get(reverse("recipe_list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Test Paneer Dish")

        response = self.client.get(self.recipe.get_absolute_url())
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Paneer")

    def test_search_by_ingredient(self):
        make_recipe("Something Else", ingredients=[("Lemon", 1, "whole")])
        response = self.client.get(reverse("recipe_list"), {"q": "paneer"})
        self.assertContains(response, "Test Paneer Dish")
        self.assertNotContains(response, "Something Else")

    def test_diet_filter(self):
        make_recipe("Vegan Thing", ingredients=[]).__class__.objects.filter(
            title="Vegan Thing"
        ).update(diet="vegan")
        response = self.client.get(reverse("recipe_list"), {"diet": "vegan"})
        self.assertContains(response, "Vegan Thing")
        self.assertNotContains(response, "Test Paneer Dish")

    def test_plan_and_shopping_list_are_public(self):
        self.assertEqual(self.client.get(reverse("plan_current")).status_code, 200)
        self.assertEqual(self.client.get(reverse("shopping_list_current")).status_code, 200)


class WriteFlowTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user(username="cook", password="test-pass-123")

    def test_create_recipe_requires_login(self):
        response = self.client.get(reverse("recipe_create"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response["Location"])

    def test_create_recipe_with_ingredients(self):
        self.client.login(username="cook", password="test-pass-123")
        data = {
            "title": "Lemon Rice Test",
            "cuisine": "South Indian",
            "diet": "vegan",
            "description": "Quick rice",
            "prep_minutes": 5,
            "cook_minutes": 10,
            "servings": 3,
            "steps": "Cook rice.\nAdd lemon.",
            "form-TOTAL_FORMS": "2",
            "form-INITIAL_FORMS": "0",
            "form-MIN_NUM_FORMS": "0",
            "form-MAX_NUM_FORMS": "1000",
            "form-0-ingredient": "Basmati rice",
            "form-0-quantity": "200",
            "form-0-unit": "g",
            "form-0-note": "",
            "form-1-ingredient": "Lemon",
            "form-1-quantity": "1.5",
            "form-1-unit": "whole",
            "form-1-note": "juiced",
        }
        response = self.client.post(reverse("recipe_create"), data, follow=True)
        self.assertEqual(response.status_code, 200)
        recipe = Recipe.objects.get(title="Lemon Rice Test")
        self.assertEqual(recipe.ingredients.count(), 2)
        self.assertEqual(recipe.slug, "lemon-rice-test")
        self.assertTrue(Ingredient.objects.filter(name="Basmati rice", aisle="pantry").exists())
        self.assertTrue(Ingredient.objects.filter(name="Lemon", aisle="produce").exists())

    def test_edit_recipe_replaces_ingredients(self):
        recipe = make_recipe("Editable", ingredients=[("Onion", 1, "whole")])
        self.client.login(username="cook", password="test-pass-123")
        data = {
            "title": "Editable v2",
            "cuisine": "Test",
            "diet": "veg",
            "description": "",
            "prep_minutes": 5,
            "cook_minutes": 5,
            "servings": 2,
            "steps": "Only step.",
            "form-TOTAL_FORMS": "1",
            "form-INITIAL_FORMS": "1",
            "form-MIN_NUM_FORMS": "0",
            "form-MAX_NUM_FORMS": "1000",
            "form-0-ingredient": "Tomato",
            "form-0-quantity": "3",
            "form-0-unit": "whole",
            "form-0-note": "",
        }
        self.client.post(reverse("recipe_update", args=[recipe.slug]), data)
        recipe.refresh_from_db()
        self.assertEqual(recipe.title, "Editable v2")
        self.assertEqual([row.ingredient.name for row in recipe.ingredients.all()], ["Tomato"])


class PlannerTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user(username="cook", password="test-pass-123")
        self.client.login(username="cook", password="test-pass-123")
        today = timezone.localdate()
        self.week_start = today - datetime.timedelta(days=today.weekday())
        self.recipe = make_recipe(
            "Tomato Pasta",
            servings=2,
            ingredients=[("Tomato", 200, "g"), ("Garlic", 2, "cloves")],
        )

    def test_add_and_remove_entry(self):
        response = self.client.post(
            reverse("plan_add_entry", args=[self.week_start.isoformat()]),
            {
                "recipe": self.recipe.pk,
                "date": self.week_start.isoformat(),
                "slot": "dinner",
                "servings": 4,
            },
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        entry = MealPlanEntry.objects.get()
        self.assertEqual(entry.effective_servings, 4)
        self.assertContains(response, "Tomato Pasta")

        self.client.post(
            reverse("plan_delete_entry", args=[self.week_start.isoformat(), entry.pk]),
            follow=True,
        )
        self.assertEqual(MealPlanEntry.objects.count(), 0)

    def test_anonymous_cannot_add(self):
        self.client.logout()
        response = self.client.post(
            reverse("plan_add_entry", args=[self.week_start.isoformat()]),
            {"recipe": self.recipe.pk, "date": self.week_start.isoformat(), "slot": "dinner"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(MealPlanEntry.objects.count(), 0)

    def test_shopping_list_merges_and_scales(self):
        other = make_recipe(
            "Tomato Soup", servings=4, ingredients=[("Tomato", 400, "g")]
        )
        plan = MealPlan.objects.create(week_start=self.week_start)
        MealPlanEntry.objects.create(
            plan=plan, date=self.week_start, slot="dinner", recipe=self.recipe, servings=4
        )  # scale 2 -> 400 g tomato, 4 cloves garlic
        MealPlanEntry.objects.create(
            plan=plan, date=self.week_start, slot="lunch", recipe=other, servings=4
        )  # scale 1 -> 400 g tomato

        response = self.client.get(reverse("shopping_list", args=[self.week_start.isoformat()]))
        self.assertEqual(response.status_code, 200)
        rows = response.context["groups"]
        produce = [group for group in rows if group["aisle"] == "produce"][0]
        tomato = [row for row in produce["rows"] if row["name"] == "Tomato"][0]
        self.assertEqual(tomato["quantity"], 800)
        self.assertEqual(sorted(tomato["recipes"]), ["Tomato Pasta", "Tomato Soup"])
        spices_or_other = [
            row for group in rows for row in group["rows"] if row["name"] == "Garlic"
        ][0]
        self.assertEqual(spices_or_other["quantity"], 4)
        self.assertEqual(response.context["item_count"], 2)

    def test_empty_week_shopping_list(self):
        response = self.client.get(reverse("shopping_list_current"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "nothing to buy")
