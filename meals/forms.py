from django import forms
from django.forms import formset_factory

from .models import Recipe


class RecipeForm(forms.ModelForm):
    class Meta:
        model = Recipe
        fields = [
            "title",
            "cuisine",
            "diet",
            "description",
            "prep_minutes",
            "cook_minutes",
            "servings",
            "steps",
        ]
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "e.g. Paneer butter masala"}),
            "cuisine": forms.TextInput(attrs={"placeholder": "e.g. Indian", "list": "cuisine-options"}),
            "description": forms.Textarea(attrs={"rows": 2, "placeholder": "One line about the dish"}),
            "steps": forms.Textarea(attrs={"rows": 8, "placeholder": "One step per line"}),
            "prep_minutes": forms.NumberInput(attrs={"min": 0, "step": 5}),
            "cook_minutes": forms.NumberInput(attrs={"min": 0, "step": 5}),
            "servings": forms.NumberInput(attrs={"min": 1}),
        }


class IngredientRowForm(forms.Form):
    ingredient = forms.CharField(
        max_length=120,
        required=False,
        widget=forms.TextInput(attrs={"placeholder": "Ingredient", "list": "ingredient-options"}),
    )
    quantity = forms.FloatField(
        required=False,
        min_value=0,
        widget=forms.NumberInput(attrs={"placeholder": "Qty", "step": "0.25", "min": 0}),
    )
    unit = forms.CharField(
        max_length=30,
        required=False,
        widget=forms.TextInput(attrs={"placeholder": "Unit (g, ml, tbsp)"}),
    )
    note = forms.CharField(
        max_length=120,
        required=False,
        widget=forms.TextInput(attrs={"placeholder": "Note (optional)"}),
    )
    DELETE = forms.BooleanField(required=False, widget=forms.CheckboxInput(attrs={"class": "row-delete"}))


IngredientFormSet = formset_factory(IngredientRowForm, extra=5, can_delete=True)


class AddToPlanForm(forms.Form):
    recipe = forms.ModelChoiceField(queryset=Recipe.objects.all(), empty_label="Choose a recipe")
    date = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}))
    slot = forms.ChoiceField(
        choices=[("breakfast", "Breakfast"), ("lunch", "Lunch"), ("dinner", "Dinner"), ("snack", "Snack")]
    )
    servings = forms.IntegerField(required=False, min_value=1, max_value=20, widget=forms.NumberInput(attrs={"placeholder": "Servings"}))
