"""Turn a typed ingredient name into an Ingredient row with a sensible aisle."""

AISLE_KEYWORDS = [
    ("dairy", ["milk", "butter", "cheese", "paneer", "yogurt", "curd", "cream", "egg", "ghee", "mozzarella", "parmesan", "feta", "cheddar"]),
    ("produce", ["onion", "tomato", "garlic", "ginger", "potato", "carrot", "spinach", "chilli", "chili", "lemon", "lime", "coriander", "cilantro", "mint", "basil", "parsley", "cucumber", "capsicum", "bell pepper", "aubergine", "eggplant", "mushroom", "avocado", "banana", "apple", "berries", "blueberry", "cabbage", "cauliflower", "peas", "beans", "spring onion", "lettuce", "zucchini", "corn", "pumpkin", "squash", "orange", "mango", "coconut", "shallot", "leek", "celery", "broccoli", "curry leaves", "thai basil"]),
    ("meat", ["chicken", "mutton", "lamb", "beef", "pork", "fish", "prawn", "shrimp", "bacon", "sausage", "tuna", "salmon"]),
    ("bakery", ["bread", "baguette", "tortilla", "bun", "pita", "naan", "pav", "croissant"]),
    ("spices", ["salt", "pepper", "cumin", "coriander powder", "turmeric", "chilli powder", "chili powder", "garam masala", "cardamom", "cinnamon", "clove", "bay leaf", "mustard seed", "fenugreek", "paprika", "oregano", "thyme", "curry powder", "saffron", "nutmeg", "asafoetida", "chaat masala", "sambar powder", "rasam powder", "kasuri methi", "chana masala powder", "dried oregano", "fennel seeds", "dried red chilli", "red chilli"]),
    ("frozen", ["frozen", "ice cream"]),
    ("pantry", ["rice", "flour", "pasta", "spaghetti", "lentil", "dal", "chana", "chickpea", "bean", "oil", "vinegar", "soy sauce", "sugar", "honey", "noodle", "oats", "breadcrumb", "stock", "broth", "tomato puree", "passata", "peanut butter", "tahini", "yeast", "baking powder", "baking soda", "cocoa", "chocolate", "raisin", "almond", "cashew", "walnut", "sesame", "mustard", "mayonnaise", "ketchup", "coconut milk", "tinned", "canned", "water", "atta", "semolina", "rava", "poha", "gram flour", "besan", "chia seeds", "peanuts", "maple syrup", "miso paste", "olives", "salsa", "curry paste", "seaweed"]),
]


# Longest keyword first, so "chilli powder" beats "chilli" and "chickpea"
# beats "peas". Without this, substring matching puts spice powders in the
# fruit and vegetable aisle.
_ORDERED_KEYWORDS = sorted(
    ((keyword, aisle) for aisle, keywords in AISLE_KEYWORDS for keyword in keywords),
    key=lambda pair: len(pair[0]),
    reverse=True,
)


def guess_aisle(name):
    lowered = name.lower()
    for keyword, aisle in _ORDERED_KEYWORDS:
        if keyword in lowered:
            return aisle
    return "other"


def get_or_create_ingredient(name):
    from .models import Ingredient

    name = " ".join(name.split())
    existing = Ingredient.objects.filter(name__iexact=name).first()
    if existing:
        return existing
    return Ingredient.objects.create(name=name, aisle=guess_aisle(name))
