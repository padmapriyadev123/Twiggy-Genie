"""Verified food photograph mappings for Twiggy Genie (Wikimedia Commons CC-licensed images + local SVG fallback)."""

from __future__ import annotations

import re

CUISINE_IMAGES: dict[str, str] = {
    'Biryani': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/d/d1/Hyderabadi_Biryani.jpg/960px-Hyderabadi_Biryani.jpg',
    'Chinese': 'https://upload.wikimedia.org/wikipedia/commons/9/9f/Hakka_Noodles%2C_Veg_Manchurian_PK009.jpg',
    'Desserts': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/7/77/1_Gulab_Jamun_Mithai_Sweets_of_India.jpg/960px-1_Gulab_Jamun_Mithai_Sweets_of_India.jpg',
    'Healthy': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/5/50/Sprouts_Salad.JPG/960px-Sprouts_Salad.JPG',
    'North Indian': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/5/50/North_Indian_Deluxe_Veg_Thali.jpg/960px-North_Indian_Deluxe_Veg_Thali.jpg',
    'Seafood': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/9/93/Malvani_thali.JPG/960px-Malvani_thali.JPG',
    'South Indian': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/8/85/South-Indian_thali.jpg/960px-South-Indian_thali.jpg',
    'Street Food': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/5/57/Pani_puri_shots.jpg/960px-Pani_puri_shots.jpg',
}

EXACT_DISH_IMAGES: dict[str, str] = {
    'aloo paratha': 'https://upload.wikimedia.org/wikipedia/commons/f/fc/Aloo_Paratha_North_Indian.jpg',
    'bhel puri': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/0/07/Bhel_puri.jpg/960px-Bhel_puri.jpg',
    'butter chicken': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/3/3c/Chicken_makhani.jpg/960px-Chicken_makhani.jpg',
    'chettinad chicken': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/9/9c/Chicken_Chettinad.jpg/960px-Chicken_Chettinad.jpg',
    'chicken kathi roll': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/0/04/Kathi_Roll.jpg/960px-Kathi_Roll.jpg',
    'chilli paneer': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/f/f5/Chilli_Paneer.JPG/960px-Chilli_Paneer.JPG',
    'chocolate brownie': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/6/68/Chocolatebrownie.JPG/960px-Chocolatebrownie.JPG',
    'chole bhature': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/4/42/Chole_Bhature-01.jpg/960px-Chole_Bhature-01.jpg',
    'crab masala': 'https://upload.wikimedia.org/wikipedia/commons/5/5d/Crab_masala.jpg',
    'dabeli': 'https://upload.wikimedia.org/wikipedia/commons/6/63/Dabeli.jpg',
    'dal makhani': 'https://upload.wikimedia.org/wikipedia/commons/f/f8/Dal_Makhani.jpg',
    'egg biryani': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/c/c8/Hyderabadi_egg_biryani.jpg/960px-Hyderabadi_egg_biryani.jpg',
    'egg fried rice': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/8/8e/Egg_Fried_rice.jpg/960px-Egg_Fried_rice.jpg',
    'fish fry': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/f/f9/Fish_fry_%28in_Kerala_style%29.jpg/960px-Fish_fry_%28in_Kerala_style%29.jpg',
    'fruit custard': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/7/72/Fruit_custard.JPG/960px-Fruit_custard.JPG',
    'grilled chicken bowl': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/b/be/Indian_Chicken_Salad.jpg/960px-Indian_Chicken_Salad.jpg',
    'gulab jamun': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/5/56/Gulab_Jamun.jpg/960px-Gulab_Jamun.jpg',
    'hyderabadi chicken biryani': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/7/7c/Hyderabadi_Chicken_Biryani.jpg/960px-Hyderabadi_Chicken_Biryani.jpg',
    'idli sambar': 'https://upload.wikimedia.org/wikipedia/commons/1/11/Idli_Sambar.JPG',
    'jeera rice': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/7/77/Jeera_rice.jpg/960px-Jeera_rice.jpg',
    'kadai paneer': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/a/aa/Kadai_Paneer.JPG/960px-Kadai_Paneer.JPG',
    'kung pao chicken': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/1/18/Kung_Pao_Chicken_With_Rice.jpg/960px-Kung_Pao_Chicken_With_Rice.jpg',
    'lemon rice': 'https://upload.wikimedia.org/wikipedia/commons/0/05/Lemon_rice.jpg',
    'masala dosa': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/f/f4/Masala_Dosa.jpg/960px-Masala_Dosa.jpg',
    'medu vada': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/c/c9/Aesthetic_Medu_Vadai.jpg/960px-Aesthetic_Medu_Vadai.jpg',
    'millet khichdi': 'https://upload.wikimedia.org/wikipedia/commons/4/43/Khichdi_Kitchiri_Khichri_comfort_food_India.jpg',
    'mutton biryani': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/e/e8/Hyderabadi_Mutton_Biryani.jpg/960px-Hyderabadi_Mutton_Biryani.jpg',
    'mysore masala dosa': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/e/e3/Mysore_masala_dosa_%282912728481%29.jpg/960px-Mysore_masala_dosa_%282912728481%29.jpg',
    'paneer biryani': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/c/cc/Paneer_Biriyani_02.jpg/960px-Paneer_Biriyani_02.jpg',
    'paneer butter masala': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/4/4e/Paneer_butter_masala.jpg/960px-Paneer_butter_masala.jpg',
    'paneer tikka salad': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/f/f2/Paneer_tikka.jpg/960px-Paneer_tikka.jpg',
    'pani puri': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/f/f1/Panipuri_with_green_chutney.jpg/960px-Panipuri_with_green_chutney.jpg',
    'pav bhaji': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/7/7e/Pav_bhaji.png/960px-Pav_bhaji.png',
    'peanut chikki': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/5/51/Peanut_Chikki_With_Caramel.jpg/960px-Peanut_Chikki_With_Caramel.jpg',
    'prawn curry': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/1/14/Goan_prawn_curry.jpg/960px-Goan_prawn_curry.jpg',
    'quinoa salad': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/c/c7/Quinoa_salad_%283329169850%29.jpg/960px-Quinoa_salad_%283329169850%29.jpg',
    'rasmalai': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/5/5f/Rasmalai%2C_Indian_Dessert.jpg/960px-Rasmalai%2C_Indian_Dessert.jpg',
    'rava upma': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/7/7b/Upma%28Uppit%29.JPG/960px-Upma%28Uppit%29.JPG',
    'rogan josh': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/e/ee/Rogan_Josh.JPG/960px-Rogan_Josh.JPG',
    'schezwan fried rice': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/7/71/Schezwan_fried_rice.jpg/960px-Schezwan_fried_rice.jpg',
    'sprouts chaat': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/5/50/Sprouts_Salad.JPG/960px-Sprouts_Salad.JPG',
    'vada pav': 'https://upload.wikimedia.org/wikipedia/commons/6/63/Vada_Pav.jpg',
    'veg dum biryani': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/2/2f/Veg_biryani.jpg/960px-Veg_biryani.jpg',
    'veg hakka noodles': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/3/39/Hakka_Noodles_tossed_with_Veggies.jpg/960px-Hakka_Noodles_tossed_with_Veggies.jpg',
    'veg manchurian': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/d/d0/Vegetable_manchurian.jpg/960px-Vegetable_manchurian.jpg',
    'veg thali (coastal)': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/9/98/South_Indian_Thali_Cropped.jpg/960px-South_Indian_Thali_Cropped.jpg',
}

DISH_KEYWORD_IMAGES: list[tuple[tuple[str, ...], str]] = [
    (("mysore masala dosa",), EXACT_DISH_IMAGES["mysore masala dosa"]),
    (("masala dosa", "dosa"), EXACT_DISH_IMAGES["masala dosa"]),
    (("idli",), EXACT_DISH_IMAGES["idli sambar"]),
    (("medu vada", "vada"), EXACT_DISH_IMAGES["medu vada"]),
    (("upma", "pongal"), EXACT_DISH_IMAGES["rava upma"]),
    (("hyderabadi", "chicken biryani"), EXACT_DISH_IMAGES["hyderabadi chicken biryani"]),
    (("mutton biryani",), EXACT_DISH_IMAGES["mutton biryani"]),
    (("egg biryani",), EXACT_DISH_IMAGES["egg biryani"]),
    (("paneer biryani",), EXACT_DISH_IMAGES["paneer biryani"]),
    (("biryani", "pulao"), EXACT_DISH_IMAGES["veg dum biryani"]),
    (("hakka", "noodle"), EXACT_DISH_IMAGES["veg hakka noodles"]),
    (("manchurian",), EXACT_DISH_IMAGES["veg manchurian"]),
    (("chilli paneer",), EXACT_DISH_IMAGES["chilli paneer"]),
    (("schezwan",), EXACT_DISH_IMAGES["schezwan fried rice"]),
    (("fried rice",), EXACT_DISH_IMAGES["egg fried rice"]),
    (("kung pao",), EXACT_DISH_IMAGES["kung pao chicken"]),
    (("pav bhaji",), EXACT_DISH_IMAGES["pav bhaji"]),
    (("vada pav",), EXACT_DISH_IMAGES["vada pav"]),
    (("pani puri",), EXACT_DISH_IMAGES["pani puri"]),
    (("bhel",), EXACT_DISH_IMAGES["bhel puri"]),
    (("dabeli",), EXACT_DISH_IMAGES["dabeli"]),
    (("kathi roll", "roll"), EXACT_DISH_IMAGES["chicken kathi roll"]),
    (("gulab jamun",), EXACT_DISH_IMAGES["gulab jamun"]),
    (("rasmalai",), EXACT_DISH_IMAGES["rasmalai"]),
    (("brownie", "chocolate"), EXACT_DISH_IMAGES["chocolate brownie"]),
    (("custard",), EXACT_DISH_IMAGES["fruit custard"]),
    (("chikki",), EXACT_DISH_IMAGES["peanut chikki"]),
    (("prawn", "shrimp"), EXACT_DISH_IMAGES["prawn curry"]),
    (("crab",), EXACT_DISH_IMAGES["crab masala"]),
    (("fish",), EXACT_DISH_IMAGES["fish fry"]),
    (("quinoa",), EXACT_DISH_IMAGES["quinoa salad"]),
    (("sprout",), EXACT_DISH_IMAGES["sprouts chaat"]),
    (("khichdi",), EXACT_DISH_IMAGES["millet khichdi"]),
    (("grilled chicken",), EXACT_DISH_IMAGES["grilled chicken bowl"]),
    (("paneer tikka",), EXACT_DISH_IMAGES["paneer tikka salad"]),
    (("butter chicken",), EXACT_DISH_IMAGES["butter chicken"]),
    (("dal makhani",), EXACT_DISH_IMAGES["dal makhani"]),
    (("kadai paneer",), EXACT_DISH_IMAGES["kadai paneer"]),
    (("paneer butter masala",), EXACT_DISH_IMAGES["paneer butter masala"]),
    (("rogan josh",), EXACT_DISH_IMAGES["rogan josh"]),
    (("chole bhature",), EXACT_DISH_IMAGES["chole bhature"]),
    (("aloo paratha", "paratha"), EXACT_DISH_IMAGES["aloo paratha"]),
    (("chettinad",), EXACT_DISH_IMAGES["chettinad chicken"]),
    (("lemon rice",), EXACT_DISH_IMAGES["lemon rice"]),
    (("jeera rice",), EXACT_DISH_IMAGES["jeera rice"]),
    (("thali",), EXACT_DISH_IMAGES["veg thali (coastal)"]),
]

CATEGORY_FALLBACK_IMAGES: dict[str, str] = {
    "Dessert": CUISINE_IMAGES["Desserts"],
    "Salad & Healthy": CUISINE_IMAGES["Healthy"],
    "South & Breakfast": CUISINE_IMAGES["South Indian"],
    "Snacks & Starters": CUISINE_IMAGES["Street Food"],
    "Rice & Biryani": CUISINE_IMAGES["Biryani"],
    "Asian & Noodles": CUISINE_IMAGES["Chinese"],
    "Main Course": CUISINE_IMAGES["North Indian"],
    "Beverage": "/images/beverage.svg",
}

FALLBACK_IMAGE = "/images/fallback-food.svg"
_VARIANT_RE = re.compile(r"\s*\((combo|large|regular|special)\)\s*$", re.IGNORECASE)


def get_restaurant_image(cuisine: str) -> str:
    return CUISINE_IMAGES.get(cuisine, FALLBACK_IMAGE)


def get_dish_image(name: str, category: str = "Main Course") -> str:
    low = (name or "").strip().lower()
    base = _VARIANT_RE.sub("", low).strip()
    if base in EXACT_DISH_IMAGES:
        return EXACT_DISH_IMAGES[base]
    for keywords, url in DISH_KEYWORD_IMAGES:
        if any(k in low for k in keywords):
            return url
    return CATEGORY_FALLBACK_IMAGES.get(category, FALLBACK_IMAGE)
