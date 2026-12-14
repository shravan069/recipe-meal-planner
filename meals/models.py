from django.db import models
from django.urls import reverse
from django.utils.text import slugify


class Ingredient(models.Model):
    """A single shopping-list item, grouped by the aisle it lives in."""

    AISLES = [
        ("produce", "Fruit & vegetables"),
        ("dairy", "Dairy & eggs"),
        ("bakery", "Bakery"),
        ("meat", "Meat & fish"),
        ("pantry", "Pantry & dry goods"),
        ("spices", "Herbs & spices"),
        ("frozen", "Frozen"),
        ("other", "Other"),
    ]

    name = models.CharField(max_length=120, unique=True)
    aisle = models.CharField(max_length=20, choices=AISLES, default="other")

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Recipe(models.Model):
    DIET_CHOICES = [
        ("veg", "Vegetarian"),
        ("vegan", "Vegan"),
        ("nonveg", "Non-vegetarian"),
    ]

    title = models.CharField(max_length=160)
    slug = models.SlugField(max_length=180, unique=True, blank=True)
    cuisine = models.CharField(max_length=60)
    diet = models.CharField(max_length=10, choices=DIET_CHOICES, default="veg")
    description = models.TextField(blank=True)
    prep_minutes = models.PositiveIntegerField(default=10)
    cook_minutes = models.PositiveIntegerField(default=20)
    servings = models.PositiveSmallIntegerField(default=2)
    steps = models.TextField(
        help_text="One step per line.",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["title"]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.title)[:170]
            slug = base
            n = 2
            while Recipe.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base}-{n}"
                n += 1
            self.slug = slug
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("recipe_detail", args=[self.slug])

    @property
    def total_minutes(self):
        return self.prep_minutes + self.cook_minutes

    @property
    def step_list(self):
        return [line.strip() for line in self.steps.splitlines() if line.strip()]


class RecipeIngredient(models.Model):
    recipe = models.ForeignKey(Recipe, on_delete=models.CASCADE, related_name="ingredients")
    ingredient = models.ForeignKey(Ingredient, on_delete=models.CASCADE, related_name="uses")
    quantity = models.FloatField(default=1)
    unit = models.CharField(max_length=30, blank=True)
    note = models.CharField(max_length=120, blank=True)
    position = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["position", "pk"]

    def __str__(self):
        return f"{self.quantity:g} {self.unit} {self.ingredient.name}".strip()


class MealPlan(models.Model):
    week_start = models.DateField(unique=True)
    note = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-week_start"]

    def __str__(self):
        return f"Week of {self.week_start:%d %b %Y}"


class MealPlanEntry(models.Model):
    SLOTS = [
        ("breakfast", "Breakfast"),
        ("lunch", "Lunch"),
        ("dinner", "Dinner"),
        ("snack", "Snack"),
    ]

    plan = models.ForeignKey(MealPlan, on_delete=models.CASCADE, related_name="entries")
    date = models.DateField()
    slot = models.CharField(max_length=10, choices=SLOTS)
    recipe = models.ForeignKey(Recipe, on_delete=models.CASCADE, related_name="plan_entries")
    servings = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        help_text="Leave blank to use the recipe's own serving count.",
    )

    class Meta:
        ordering = ["date", "slot"]

    def __str__(self):
        return f"{self.date:%a %d %b} {self.slot}: {self.recipe.title}"

    @property
    def effective_servings(self):
        return self.servings or self.recipe.servings

    @property
    def scale(self):
        if not self.recipe.servings:
            return 1
        return self.effective_servings / self.recipe.servings
