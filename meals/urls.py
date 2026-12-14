from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("recipes/", views.recipe_list, name="recipe_list"),
    path("recipes/new/", views.recipe_create, name="recipe_create"),
    path("recipes/<slug:slug>/", views.recipe_detail, name="recipe_detail"),
    path("recipes/<slug:slug>/edit/", views.recipe_update, name="recipe_update"),
    path("recipes/<slug:slug>/delete/", views.recipe_delete, name="recipe_delete"),
    path("plan/", views.plan_week, name="plan_current"),
    path("plan/<str:week_start>/", views.plan_week, name="plan_week"),
    path("plan/<str:week_start>/add/", views.plan_add_entry, name="plan_add_entry"),
    path("plan/<str:week_start>/clear/", views.plan_clear, name="plan_clear"),
    path("plan/<str:week_start>/entry/<int:entry_id>/delete/", views.plan_delete_entry, name="plan_delete_entry"),
    path("shopping-list/", views.shopping_list, name="shopping_list_current"),
    path("shopping-list/<str:week_start>/", views.shopping_list, name="shopping_list"),
]
