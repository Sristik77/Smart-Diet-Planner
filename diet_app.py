import streamlit as st
import pandas as pd
import json
import os
import datetime

from diet_engine import User, DietGoal, FOOD_DB, generate_meal_plan, FoodItem

# -------------------------------------------------------------
# USER STORAGE (simple local JSON file)
# -------------------------------------------------------------

USERS_FILE = "users.json"
HISTORY_FILE = "calorie_history.json"


def load_users() -> dict:
    if not os.path.exists(USERS_FILE):
        return {}
    try:
        with open(USERS_FILE, "r") as f:
            return json.load(f)
    except Exception:
        return {}


def save_users(users: dict):
    try:
        with open(USERS_FILE, "w") as f:
            json.dump(users, f, indent=2)
    except Exception:
        pass


# -------------------------------------------------------------
# EXTEND FOOD DATABASE WITH INDIAN + EXTRA ITEMS
# -------------------------------------------------------------

EXTRA_FOODS = {
    "chapati": FoodItem("Chapati", 120, 3.0, 3.0, 18.0, "1 piece"),
    "dal": FoodItem("Dal (Cooked)", 116, 9.0, 3.0, 20.0, "100g"),
    "paneer": FoodItem("Paneer", 265, 18.0, 20.0, 6.0, "100g"),
    "idli": FoodItem("Idli", 58, 2.0, 0.4, 12.0, "1 idli"),
    "dosa": FoodItem("Dosa", 133, 2.7, 3.7, 22.0, "1 dosa"),
    "tofu": FoodItem("Tofu", 76, 8.0, 4.8, 1.9, "100g"),
    "rajma": FoodItem("Rajma (Cooked)", 140, 9.0, 0.8, 25.0, "100g"),
    "chickpeas": FoodItem("Chickpeas (Cooked)", 164, 9.0, 2.6, 27.4, "100g"),
    "soy_milk": FoodItem("Soy Milk", 54, 3.3, 1.8, 6.3, "100 ml"),
}

FOOD_DB.update(EXTRA_FOODS)

# -------------------------------------------------------------
# CONSTANTS
# -------------------------------------------------------------

ACTIVITY_MAP = {
    "Sedentary (little or no exercise)": 1.2,
    "Light (1–3 days/week)": 1.375,
    "Moderate (3–5 days/week)": 1.55,
    "Active (6–7 days/week)": 1.725,
    "Extra active": 1.9,
}

GOAL_OPTIONS = {
    "Maintain weight": "maintain",
    "Lose weight (fat loss)": "lose",
    "Gain weight (muscle gain)": "gain",
}

DIET_TYPES = [
    "Balanced (Veg + Non-veg)",
    "Vegetarian only",
    "Non-vegetarian focus",
]

VEG_KEYS = [
    "paneer",
    "chapati",
    "dal",
    "idli",
    "dosa",
    "tofu",
    "rajma",
    "chickpeas",
    "brown_rice",
    "oats",
    "yogurt",
    "apple",
    "broccoli",
    "sweet_potato",
    "almonds",
    "avocado",
    "soy_milk",
]

NONVEG_KEYS = [
    "chicken_breast",
    "salmon",
    "egg",
    "brown_rice",
    "oats",
    "apple",
    "broccoli",
    "sweet_potato",
    "almonds",
    "avocado",
    "yogurt",
]

# -------------------------------------------------------------
# HISTORY HELPERS
# -------------------------------------------------------------


def load_history():
    if not os.path.exists(HISTORY_FILE):
        return {}
    try:
        with open(HISTORY_FILE, "r") as f:
            return json.load(f)
    except Exception:
        return {}


def save_history(history: dict):
    try:
        with open(HISTORY_FILE, "w") as f:
            json.dump(history, f, indent=2)
    except Exception:
        pass


# -------------------------------------------------------------
# DIET FILTER
# -------------------------------------------------------------

def filter_foods_by_diet(diet_type: str) -> dict:
    if diet_type == "Balanced (Veg + Non-veg)":
        return FOOD_DB

    filtered = {}
    for key, item in FOOD_DB.items():
        if diet_type == "Vegetarian only" and key in VEG_KEYS:
            filtered[key] = item
        elif diet_type == "Non-vegetarian focus" and key in NONVEG_KEYS:
            filtered[key] = item
    return filtered


# -------------------------------------------------------------
# BMI + HEALTH
# -------------------------------------------------------------

def get_bmi_insights(weight, height_cm):
    h_m = height_cm / 100
    bmi = weight / (h_m ** 2)

    if bmi < 18.5:
        return bmi, "Underweight", "Increase calorie intake with balanced meals."
    elif bmi < 24.9:
        return bmi, "Healthy Weight", "Maintain balanced nutrition and activity."
    elif bmi < 29.9:
        return bmi, "Overweight", "Calorie deficit + regular physical activity recommended."
    else:
        return bmi, "Obese", "Adopt a structured nutrition plan."


# -------------------------------------------------------------
# RECIPE TEXT (for instructions panel)
# -------------------------------------------------------------

MEAL_INSTRUCTIONS = {
    "Breakfast": (
        "• Combine the listed items into one or two simple dishes.\n"
        "• Keep it light but protein-rich.\n"
        "• Avoid heavy frying; prefer boiling, steaming or sautéing."
    ),
    "Lunch": (
        "• Use one carb source (rice/chapati) with one protein (dal, paneer, chicken, etc.).\n"
        "• Add at least one vegetable item.\n"
        "• Limit deep-fried side dishes."
    ),
    "Dinner": (
        "• Keep dinner slightly lighter than lunch.\n"
        "• Focus on protein + vegetables.\n"
        "• Eat at least 2–3 hours before sleep."
    ),
}


# -------------------------------------------------------------
# AUTH SCREEN (LOGIN + SIGN UP IN ONE PLACE)
# -------------------------------------------------------------

def auth_screen():
    # keep inputs a fixed width so they don't stretch weirdly
    st.markdown(
        """
        <style>
        div[data-testid="stTextInput"] {
            max-width: 400px;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        "<h1 style='text-align:center;'>🍽 Smart Diet Planner</h1>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "<p style='text-align:center;'>Login or create a new account to continue.</p>",
        unsafe_allow_html=True,
    )

    mode = st.radio("Choose an option:", ["Login", "Sign up"], horizontal=True)

    username = st.text_input("Username")
    password = st.text_input("Password", type="password")

    confirm = None
    if mode == "Sign up":
        confirm = st.text_input("Confirm password", type="password")

    status_placeholder = st.empty()

    if st.button(mode):
        users = load_users()

        if not username or not password:
            status_placeholder.error("Please enter both username and password.")
            return

        if mode == "Sign up":
            if username in users:
                status_placeholder.error("Username already exists. Please login instead.")
                return
            if password != confirm:
                status_placeholder.error("Passwords do not match.")
                return
            users[username] = {"password": password}
            save_users(users)
            st.session_state["user"] = username
            st.success("Account created! Logging you in...")
            st.rerun()

        else:  # Login
            if username not in users or users[username]["password"] != password:
                status_placeholder.error("Invalid username or password.")
                return
            st.session_state["user"] = username
            st.success("Login successful!")
            st.rerun()

    st.caption("Note: This is a simple local login. Data is stored only in 'users.json' on your device.")


# -------------------------------------------------------------
# MAIN APP UI (AFTER LOGIN)
# -------------------------------------------------------------

st.set_page_config(page_title="Smart Diet Planner", layout="wide")


def run_app():

    # ---- Global styling for tabs & headings ----
    st.markdown(
        """
        <style>
        h1 { font-size: 42px !important; }
        h2 { font-size: 30px !important; }
        .stTabs [role="tab"] {
            font-size: 20px;
            padding: 10px 18px;
        }
        .stTabs [role="tab"][aria-selected="true"] {
            font-weight: 700;
            border-bottom: 3px solid #FF5733;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    # TITLE
    st.markdown(
        "<h1 style='text-align:center;color:#222;'>🍽 Smart Diet Recommendation Engine</h1>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "<p style='text-align:center;font-size:18px;color:#555;'>Personalized macros, "
        "meal planning and progress insights using BMR/TDEE and a greedy optimization algorithm.</p>",
        unsafe_allow_html=True,
    )
    st.markdown("<br>", unsafe_allow_html=True)

    # ------------------ SIDEBAR ------------------
    with st.sidebar:
        st.markdown("### Logged in as:")
        st.write(f"**{st.session_state.get('user', 'Guest')}**")

        st.markdown("<h2>User Profile</h2>", unsafe_allow_html=True)

        age = st.number_input("Age (years)", 10, 100, 20)
        gender = st.radio("Gender", ["Male", "Female"])
        height_cm = st.number_input("Height (cm)", 120.0, 220.0, 165.0)
        weight_kg = st.number_input("Weight (kg)", 35.0, 200.0, 60.0)

        st.markdown("<h2>Lifestyle</h2>", unsafe_allow_html=True)
        activity_label = st.selectbox("Activity level", list(ACTIVITY_MAP.keys()))

        st.markdown("<h2>Diet Type</h2>", unsafe_allow_html=True)
        diet_type = st.selectbox("Diet type", DIET_TYPES)

        st.markdown("<h2>Goal</h2>", unsafe_allow_html=True)
        goal_label = st.selectbox("Goal", list(GOAL_OPTIONS.keys()))

        generate = st.button("Generate Plan")

        # ---- logout button moved below generate button ----
        st.markdown("---")
        if st.button("Logout"):
            st.session_state.pop("user", None)
            st.rerun()

    if not generate:
        st.info("Enter your details and click **Generate Plan** to view the dashboards.")
        return

    # ------------------ CALCULATIONS ------------------
    bmi, bmi_status, bmi_tip = get_bmi_insights(weight_kg, height_cm)

    user = User(age, gender, height_cm, weight_kg, ACTIVITY_MAP[activity_label])
    goal = DietGoal(user, GOAL_OPTIONS[goal_label])
    targets = goal.get_targets()

    filtered_db = filter_foods_by_diet(diet_type)
    meal_plan, final_intake = generate_meal_plan(targets, filtered_db)

    if not meal_plan:
        st.error("Unable to generate a meal plan. Try changing diet type or goal.")
        return

    # Split into B / L / D
    breakfast = meal_plan[:2]
    lunch = meal_plan[2:4]
    dinner = meal_plan[4:]

    # Helper for calories per meal
    def meal_calories(items):
        total = 0.0
        for fi, grams in items:
            total += fi.calories * (grams / 100.0)
        return total

    # ------------------ UPDATE HISTORY (REAL DATA) ------------------
    today_total_calories = final_intake["calories"]
    today_str = datetime.date.today().isoformat()

    history = load_history()
    history[today_str] = float(today_total_calories)
    save_history(history)

    all_dates = sorted(history.keys())
    last_7 = all_dates[-7:]
    weekly_df = pd.DataFrame(
        {"Date": last_7, "Calories": [history[d] for d in last_7]}
    ).set_index("Date")

    macro_df = pd.DataFrame(
        {
            "Macro": ["Protein", "Fat", "Carbs"],
            "Target": [targets["protein"], targets["fat"], targets["carbs"]],
            "Actual": [
                final_intake["protein"],
                final_intake["fat"],
                final_intake["carbs"],
            ],
        }
    ).set_index("Macro")

    cal_df = pd.DataFrame(
        {
            "Meal": ["Breakfast", "Lunch", "Dinner"],
            "Calories": [
                meal_calories(breakfast),
                meal_calories(lunch),
                meal_calories(dinner),
            ],
        }
    ).set_index("Meal")

    # ------------------ MAIN TABS ------------------
    tab_dash, tab_meal, tab_graphs, tab_progress = st.tabs(
        ["🏠 Home Dashboard", "🍽 Meal Planner", "📊 Graphs", "📈 Progress Tracking"]
    )

    # ==== TAB 1 — HOME DASHBOARD ====
    with tab_dash:
        st.markdown("<h2>Overview</h2>", unsafe_allow_html=True)

        c1, c2, c3 = st.columns(3)
        c1.metric("BMI", f"{bmi:.1f}")
        c2.metric("BMI Category", bmi_status)
        c3.write(f"Health Tip: {bmi_tip}")

        st.markdown("<h2>Daily Targets vs Current Plan</h2>", unsafe_allow_html=True)

        t1, t2, t3, t4 = st.columns(4)
        t1.metric(
            "Calories (kcal)",
            f"{targets['calories']:.0f}",
            f"{final_intake['calories'] - targets['calories']:+.0f}",
        )
        t2.metric(
            "Protein (g)",
            f"{targets['protein']:.1f}",
            f"{final_intake['protein'] - targets['protein']:+.1f}",
        )
        t3.metric(
            "Fat (g)",
            f"{targets['fat']:.1f}",
            f"{final_intake['fat'] - targets['fat']:+.1f}",
        )
        t4.metric(
            "Carbs (g)",
            f"{targets['carbs']:.1f}",
            f"{final_intake['carbs'] - targets['carbs']:+.1f}",
        )

        st.write(
            "Use the **Graphs** tab for visual comparisons and the **Progress** tab "
            "to see completion bars for today."
        )

    # ==== TAB 2 — MEAL PLANNER ====
    with tab_meal:
        st.markdown("<h2>Meal Planner</h2>", unsafe_allow_html=True)
        st.write(
            "Each section shows ingredients suggested by the engine and simple guidelines for serving."
        )

        def meal_section(title: str, items):
            st.markdown(f"### {title}")
            col_ing, col_inst = st.columns([2, 3])

            with col_ing:
                st.markdown("**Ingredients (from plan)**")
                rows = [{"Food": fi.name, "Amount (g)": f"{grams:.0f}"} for fi, grams in items]
                st.table(rows)

            with col_inst:
                st.markdown("**Instructions / Serving Suggestions**")
                st.write(
                    MEAL_INSTRUCTIONS.get(
                        title, "Combine these foods into a simple, balanced plate."
                    )
                )

            st.markdown("---")

        meal_section("Breakfast", breakfast)
        meal_section("Lunch", lunch)
        meal_section("Dinner", dinner)

        st.markdown("#### Download This Plan")
        text = "Your Meal Plan:\n\n"
        for fi, grams in meal_plan:
            text += f"- {fi.name}: {grams:.0f} g\n"
        st.download_button(
            "Download as Text File", text, "meal_plan.txt", "text/plain"
        )

    # ==== TAB 3 — GRAPHS ====
    with tab_graphs:
        st.markdown("<h2>Graphs</h2>", unsafe_allow_html=True)

        st.markdown("#### Macro Target vs Actual (Today)")
        st.bar_chart(macro_df)

        st.markdown("#### Calories by Meal (Today)")
        st.bar_chart(cal_df)

        st.markdown("#### Weekly Calorie Trend (Last 7 Days)")
        if weekly_df.empty:
            st.info(
                "No history available yet. Generate plans on different days to build this chart."
            )
        else:
            st.line_chart(weekly_df)

        st.caption(
            "The weekly trend is based on the actual total calories of your generated plans, "
            "stored locally in 'calorie_history.json'."
        )

    # ==== TAB 4 — PROGRESS TRACKING ====
    with tab_progress:
        st.markdown("<h2>Progress Tracking</h2>", unsafe_allow_html=True)
        st.write("Shows how close today’s meal plan is to your macro targets.")

        col_p, col_f, col_c = st.columns(3)

        p_frac = (
            min(1.0, final_intake["protein"] / targets["protein"])
            if targets["protein"] > 0
            else 0
        )
        f_frac = (
            min(1.0, final_intake["fat"] / targets["fat"]) if targets["fat"] > 0 else 0
        )
        c_frac = (
            min(1.0, final_intake["carbs"] / targets["carbs"])
            if targets["carbs"] > 0
            else 0
        )

        col_p.write(
            f"Protein: {final_intake['protein']:.1f} / {targets['protein']:.1f} g"
        )
        col_p.progress(p_frac)

        col_f.write(
            f"Fat: {final_intake['fat']:.1f} / {targets['fat']:.1f} g"
        )
        col_f.progress(f_frac)

        col_c.write(
            f"Carbs: {final_intake['carbs']:.1f} / {targets['carbs']:.1f} g"
        )
        col_c.progress(c_frac)

        st.caption(
            "Bars close to 100% indicate that your current plan closely matches the macro targets."
        )


# -------------------------------------------------------------
# ENTRY POINT
# -------------------------------------------------------------

def main():
    if "user" not in st.session_state:
        auth_screen()
    else:
        run_app()


if __name__ == "__main__":
    main()
