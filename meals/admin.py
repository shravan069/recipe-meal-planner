from django.contrib import admin

from .models import Ingredient, MealPlan, MealPlanEntry, Recipe, RecipeIngredient


class RecipeIngredientInline(admin.TabularInline):
    model = RecipeIngredient
    extra = 1


@admin.register(Recipe)
class RecipeAdmin(admin.ModelAdmin):
    list_display = ("title", "cuisine", "diet", "servings", "total_minutes")
    list_filter = ("cuisine", "diet")
    search_fields = ("title", "cuisine", "ingredients__ingredient__name")
    prepopulated_fields = {"slug": ("title",)}
    inlines = [RecipeIngredientInline]


@admin.register(Ingredient)
class IngredientAdmin(admin.ModelAdmin):
    list_display = ("name", "aisle")
    list_filter = ("aisle",)
    search_fields = ("name",)


class MealPlanEntryInline(admin.TabularInline):
    model = MealPlanEntry
    extra = 0


@admin.register(MealPlan)
class MealPlanAdmin(admin.ModelAdmin):
    list_display = ("week_start", "note", "entry_count")
    inlines = [MealPlanEntryInline]

    @admin.display(description="Meals")
    def entry_count(self, obj):
        return obj.entries.count()


@admin.register(MealPlanEntry)
class MealPlanEntryAdmin(admin.ModelAdmin):
    list_display = ("date", "slot", "recipe", "servings")
    list_filter = ("slot",)
