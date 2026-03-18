import random
from typing import Dict, List, Tuple

# -----------------------------------------------------------
# 1. OOP: Food Item
# -----------------------------------------------------------

class FoodItem:
    """
    Represents a single food item with macro nutrients.
    """
    def __init__(self, name: str, calories: float, protein: float,
                 fat: float, carbs: float, serving_size: str):
        self.name = name
        self.calories = calories
        self.protein = protein
        self.fat = fat
        self.carbs = carbs
        self.serving_size = serving_size

    def __repr__(self) -> str:
        return f"{self.name} ({self.calories:.0f} kcal)"


# -----------------------------------------------------------
# 2. OOP: User Profile
# -----------------------------------------------------------

class User:
    """
    Stores user's age, gender, body metrics & activity level.
    """
    def __init__(self, age: int, gender: str,
                 height_cm: float, weight_kg: float,
                 activity_level: float):
        self.age = age
        self.gender = gender.lower()
        self.height_cm = height_cm
        self.weight_kg = weight_kg
        self.activity_level = activity_level


# -----------------------------------------------------------
# 3. OOP: Diet Goal Calculation (BMR + TDEE)
# -----------------------------------------------------------

class DietGoal:
    """
    Calculates BMR, TDEE and daily macro targets.
    """
    def __init__(self, user: User, target_goal: str):
        self.user = user
        self.target_goal = target_goal  # maintain | lose | gain

        self.calories_target = 0.0
        self.protein_ratio = 0.0
        self.fat_ratio = 0.0
        self.carbs_ratio = 0.0

        self._calculate_targets()

    def _calculate_targets(self):
        """
        Uses Mifflin-St Jeor Equation to compute daily calorie & macro needs.
        """

        # ---- BMR calculation ----
        if self.user.gender == "male":
            bmr = (
                10 * self.user.weight_kg
                + 6.25 * self.user.height_cm
                - 5 * self.user.age
                + 5
            )
        elif self.user.gender == "female":
            bmr = (
                10 * self.user.weight_kg
                + 6.25 * self.user.height_cm
                - 5 * self.user.age
                - 161
            )
        else:
            raise ValueError("Gender must be 'male' or 'female'")

        # ---- TDEE ----
        tdee = bmr * self.user.activity_level

        # ---- Adjust calories based on goal ----
        if self.target_goal == "maintain":
            self.calories_target = tdee
            self.protein_ratio, self.fat_ratio, self.carbs_ratio = 0.30, 0.30, 0.40

        elif self.target_goal == "lose":
            self.calories_target = tdee - 500
            self.protein_ratio, self.fat_ratio, self.carbs_ratio = 0.40, 0.25, 0.35

        elif self.target_goal == "gain":
            self.calories_target = tdee + 300
            self.protein_ratio, self.fat_ratio, self.carbs_ratio = 0.35, 0.25, 0.40

        else:
            raise ValueError("Goal must be maintain, lose or gain")

        # ---- Convert ratios to grams ----
        self.protein_g_target = (self.calories_target * self.protein_ratio) / 4
        self.fat_g_target = (self.calories_target * self.fat_ratio) / 9
        self.carbs_g_target = (self.calories_target * self.carbs_ratio) / 4

    def get_targets(self) -> Dict[str, float]:
        return {
            "calories": self.calories_target,
            "protein": self.protein_g_target,
            "fat": self.fat_g_target,
            "carbs": self.carbs_g_target,
        }


# -----------------------------------------------------------
# 4. Food Database (Dictionary)
# -----------------------------------------------------------

FOOD_DB: Dict[str, FoodItem] = {
    "chicken_breast": FoodItem("Chicken Breast", 165, 31.0, 3.6, 0.0, "100g"),
    "sweet_potato":  FoodItem("Sweet Potato", 86, 1.6, 0.1, 20.1, "100g"),
    "broccoli":      FoodItem("Broccoli", 34, 2.8, 0.4, 6.6, "100g"),
    "salmon":        FoodItem("Salmon Fillet", 208, 20.4, 13.4, 0.0, "100g"),
    "oats":          FoodItem("Rolled Oats", 389, 16.9, 6.9, 66.3, "100g dry"),
    "egg":           FoodItem("Whole Egg", 155, 12.6, 10.6, 1.1, "100g (2 eggs)"),
    "avocado":       FoodItem("Avocado", 160, 2.0, 14.6, 8.5, "100g"),
    "brown_rice":    FoodItem("Cooked Brown Rice", 123, 2.7, 0.9, 25.6, "100g"),
    "yogurt":        FoodItem("Greek Yogurt (Plain)", 59, 10.2, 0.4, 3.6, "100g"),
    "apple":         FoodItem("Apple", 52, 0.3, 0.2, 13.8, "100g"),
    "almonds":       FoodItem("Almonds", 579, 21.2, 49.9, 21.6, "100g"),
}


# -----------------------------------------------------------
# 5. Meal Plan Generator (Greedy + Variety + No repetition)
# -----------------------------------------------------------

def generate_meal_plan(
    targets: Dict[str, float], food_db: Dict[str, FoodItem]
) -> Tuple[List[Tuple[FoodItem, float]], Dict[str, float]]:
    """
    Greedy + Variety algorithm:
    - Adds foods based on macro deficit.
    - Avoids repeating the same item too many times.
    - Stops when macros are nearly satisfied.
    """

    current = {"calories": 0.0, "protein": 0.0, "fat": 0.0, "carbs": 0.0}
    plan: List[Tuple[FoodItem, float]] = []

    used_count = {food.name: 0 for food in food_db.values()}
    max_uses_per_food = 1  # each food appears only once

    macros = ["protein", "fat", "carbs"]

    for _ in range(60):
        deficit = {m: targets[m] - current[m] for m in macros}

        if all(deficit[m] < 10 for m in macros) or (
            targets["calories"] - current["calories"] < 120
        ):
            break

        most_needed = max(deficit, key=lambda m: deficit[m])

        ranked = sorted(
            food_db.values(),
            key=lambda f: getattr(f, most_needed) / f.calories if f.calories > 0 else 0,
            reverse=True,
        )

        ranked = [f for f in ranked if used_count[f.name] < max_uses_per_food]

        if not ranked:
            break

        top_choice = random.choice(ranked[:3])

        # more realistic amounts
        amount_needed = deficit[most_needed]
        base_grams = (amount_needed * 0.35) * (100 / getattr(top_choice, most_needed))
        grams = max(40.0, min(100.0, base_grams))  # between 40g and 100g

        if grams < 40:
            continue

        factor = grams / 100.0

        if current["calories"] + top_choice.calories * factor > targets["calories"] * 1.1:
            break

        current["calories"] += top_choice.calories * factor
        current["protein"] += top_choice.protein * factor
        current["fat"] += top_choice.fat * factor
        current["carbs"] += top_choice.carbs * factor

        plan.append((top_choice, grams))
        used_count[top_choice.name] += 1

    return plan, current
