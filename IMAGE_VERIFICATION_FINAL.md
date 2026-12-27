# Twiggy Genie — Final Food Image Verification Report

## Summary

- **Total Base Dish Types Verified:** 46 / 46 (covering all 230 dish name variants and all 3,000 dishes in `data/clean/dishes_clean.json`)
- **Total Restaurant Cuisines Verified:** 8 / 8 (covering all 120 restaurants in `data/clean/restaurants_clean.json`)
- **Source & Licensing:** Wikimedia Commons CC-licensed food photographs (`CC BY-SA 2.0 / 3.0 / 4.0` and compatible licenses) with local SVG fallback (`/images/fallback-food.svg`).
- **Verification Method:**
  1. Queried Wikimedia Commons API (`commons.wikimedia.org/w/api.php`) for each dish and cuisine file to retrieve direct `upload.wikimedia.org` / `thumb.wikimedia.org` URLs, dimensions, and `extmetadata` license info.
  2. Verified `HTTP 200` and `Content-Type: image/jpeg` or `image/png` via `HEAD` requests on all 54 image URLs (0 errors).
  3. Verified via automated pytest (`test_food_image_mappings_cover_all_dishes_and_cuisines`) that all 120 restaurants and 3,000 dishes resolve to HTTPS food photographs rather than generic fallback placeholders.
  4. Verified live backend `/api/restaurants` returns `https://` image URLs for all 120 restaurants.
  5. Added `frontend/src/components/FoodImage.tsx` with shimmer loading placeholders, `object-cover` aspect-ratio preservation, `referrerPolicy="no-referrer"`, and automatic fallback to `/images/fallback-food.svg` on error.
  - *Note:* Automated Chrome DevTools visual rendering could not be executed because Chrome remote debugging (`DevToolsActivePort`) was not enabled on the host.

## Restaurant Cuisine Photographs (8 / 8)

| Cuisine | Wikimedia File | License | Dimensions | HTTP Status | URL |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Biryani | `File:Hyderabadi_Biryani.jpg` | CC BY-SA 2.0 | 640x960 | 200 (image/jpeg) | https://thumb.wikimedia.org/wikipedia/commons/thumb/d/d1/Hyderabadi_Biryani.jpg/960px-Hyderabadi_Biryani.jpg |
| Chinese | `File:Hakka_Noodles,_Veg_Manchurian_PK009.jpg` | CC BY-SA 4.0 | 640x800 | 200 (image/jpeg) | https://upload.wikimedia.org/wikipedia/commons/9/9f/Hakka_Noodles%2C_Veg_Manchurian_PK009.jpg |
| Desserts | `File:1_Gulab_Jamun_Mithai_Sweets_of_India.jpg` | CC BY 2.0 | 640x394 | 200 (image/jpeg) | https://thumb.wikimedia.org/wikipedia/commons/thumb/7/77/1_Gulab_Jamun_Mithai_Sweets_of_India.jpg/960px-1_Gulab_Jamun_Mithai_Sweets_of_India.jpg |
| Healthy | `File:Sprouts_Salad.JPG` | CC BY-SA 4.0 | 640x427 | 200 (image/jpeg) | https://thumb.wikimedia.org/wikipedia/commons/thumb/5/50/Sprouts_Salad.JPG/960px-Sprouts_Salad.JPG |
| North Indian | `File:North_Indian_Deluxe_Veg_Thali.jpg` | CC BY-SA 4.0 | 640x559 | 200 (image/jpeg) | https://thumb.wikimedia.org/wikipedia/commons/thumb/5/50/North_Indian_Deluxe_Veg_Thali.jpg/960px-North_Indian_Deluxe_Veg_Thali.jpg |
| Seafood | `File:Malvani_thali.JPG` | CC BY-SA 4.0 | 640x480 | 200 (image/jpeg) | https://thumb.wikimedia.org/wikipedia/commons/thumb/9/93/Malvani_thali.JPG/960px-Malvani_thali.JPG |
| South Indian | `File:South-Indian_thali.jpg` | CC BY-SA 4.0 | 640x480 | 200 (image/jpeg) | https://thumb.wikimedia.org/wikipedia/commons/thumb/8/85/South-Indian_thali.jpg/960px-South-Indian_thali.jpg |
| Street Food | `File:Pani_puri_shots.jpg` | CC BY-SA 4.0 | 640x962 | 200 (image/jpeg) | https://thumb.wikimedia.org/wikipedia/commons/thumb/5/57/Pani_puri_shots.jpg/960px-Pani_puri_shots.jpg |

## Individual Dish Photographs (46 Base Dishes / 3,000 Catalog Items)

| Base Dish | Wikimedia File | License | Dimensions | HTTP Status | URL |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Aloo Paratha | `File:Aloo_Paratha_North_Indian.jpg` | CC BY-SA 3.0 | 640x546 | 200 (image/jpeg) | https://upload.wikimedia.org/wikipedia/commons/f/fc/Aloo_Paratha_North_Indian.jpg |
| Bhel Puri | `File:Bhel_puri.jpg` | CC BY-SA 4.0 | 640x480 | 200 (image/jpeg) | https://thumb.wikimedia.org/wikipedia/commons/thumb/0/07/Bhel_puri.jpg/960px-Bhel_puri.jpg |
| Butter Chicken | `File:Chicken_makhani.jpg` | CC BY-SA 2.0 | 640x426 | 200 (image/jpeg) | https://thumb.wikimedia.org/wikipedia/commons/thumb/3/3c/Chicken_makhani.jpg/960px-Chicken_makhani.jpg |
| Chettinad Chicken | `File:Chicken_Chettinad.jpg` | CC BY-SA 4.0 | 640x360 | 200 (image/jpeg) | https://thumb.wikimedia.org/wikipedia/commons/thumb/9/9c/Chicken_Chettinad.jpg/960px-Chicken_Chettinad.jpg |
| Chicken Kathi Roll | `File:Kathi_Roll.jpg` | CC BY-SA 4.0 | 640x853 | 200 (image/jpeg) | https://thumb.wikimedia.org/wikipedia/commons/thumb/0/04/Kathi_Roll.jpg/960px-Kathi_Roll.jpg |
| Chilli Paneer | `File:Chilli_Paneer.JPG` | CC BY-SA 4.0 | 640x427 | 200 (image/jpeg) | https://thumb.wikimedia.org/wikipedia/commons/thumb/f/f5/Chilli_Paneer.JPG/960px-Chilli_Paneer.JPG |
| Chocolate Brownie | `File:Chocolatebrownie.JPG` | CC BY-SA 3.0 | 640x537 | 200 (image/jpeg) | https://thumb.wikimedia.org/wikipedia/commons/thumb/6/68/Chocolatebrownie.JPG/960px-Chocolatebrownie.JPG |
| Chole Bhature | `File:Chole_Bhature-01.jpg` | CC BY-SA 4.0 | 640x853 | 200 (image/jpeg) | https://thumb.wikimedia.org/wikipedia/commons/thumb/4/42/Chole_Bhature-01.jpg/960px-Chole_Bhature-01.jpg |
| Crab Masala | `File:Crab_masala.jpg` | CC BY-SA 4.0 | 640x427 | 200 (image/jpeg) | https://upload.wikimedia.org/wikipedia/commons/5/5d/Crab_masala.jpg |
| Dabeli | `File:Dabeli.jpg` | CC BY-SA 3.0 | 640x426 | 200 (image/jpeg) | https://upload.wikimedia.org/wikipedia/commons/6/63/Dabeli.jpg |
| Dal Makhani | `File:Dal_Makhani.jpg` | CC BY-SA 2.0 | 640x427 | 200 (image/jpeg) | https://upload.wikimedia.org/wikipedia/commons/f/f8/Dal_Makhani.jpg |
| Egg Biryani | `File:Hyderabadi_egg_biryani.jpg` | CC BY-SA 4.0 | 640x480 | 200 (image/jpeg) | https://thumb.wikimedia.org/wikipedia/commons/thumb/c/c8/Hyderabadi_egg_biryani.jpg/960px-Hyderabadi_egg_biryani.jpg |
| Egg Fried Rice | `File:Egg_Fried_rice.jpg` | CC BY-SA 4.0 | 640x480 | 200 (image/jpeg) | https://thumb.wikimedia.org/wikipedia/commons/thumb/8/8e/Egg_Fried_rice.jpg/960px-Egg_Fried_rice.jpg |
| Fish Fry | `File:Fish_fry_(in_Kerala_style).jpg` | CC BY-SA 4.0 | 640x480 | 200 (image/jpeg) | https://thumb.wikimedia.org/wikipedia/commons/thumb/f/f9/Fish_fry_%28in_Kerala_style%29.jpg/960px-Fish_fry_%28in_Kerala_style%29.jpg |
| Fruit Custard | `File:Fruit_custard.JPG` | CC BY-SA 4.0 | 640x360 | 200 (image/jpeg) | https://thumb.wikimedia.org/wikipedia/commons/thumb/7/72/Fruit_custard.JPG/960px-Fruit_custard.JPG |
| Grilled Chicken Bowl | `File:Indian_Chicken_Salad.jpg` | CC BY-SA 4.0 | 640x853 | 200 (image/jpeg) | https://thumb.wikimedia.org/wikipedia/commons/thumb/b/be/Indian_Chicken_Salad.jpg/960px-Indian_Chicken_Salad.jpg |
| Gulab Jamun | `File:Gulab_Jamun.jpg` | CC BY-SA 3.0 | 640x433 | 200 (image/jpeg) | https://thumb.wikimedia.org/wikipedia/commons/thumb/5/56/Gulab_Jamun.jpg/960px-Gulab_Jamun.jpg |
| Hyderabadi Chicken Biryani | `File:Hyderabadi_Chicken_Biryani.jpg` | CC BY 2.0 | 640x427 | 200 (image/jpeg) | https://thumb.wikimedia.org/wikipedia/commons/thumb/7/7c/Hyderabadi_Chicken_Biryani.jpg/960px-Hyderabadi_Chicken_Biryani.jpg |
| Idli Sambar | `File:Idli_Sambar.JPG` | CC BY-SA 3.0 | 640x480 | 200 (image/jpeg) | https://upload.wikimedia.org/wikipedia/commons/1/11/Idli_Sambar.JPG |
| Jeera Rice | `File:Jeera_rice.jpg` | CC BY-SA 4.0 | 640x480 | 200 (image/jpeg) | https://thumb.wikimedia.org/wikipedia/commons/thumb/7/77/Jeera_rice.jpg/960px-Jeera_rice.jpg |
| Kadai Paneer | `File:Kadai_Paneer.JPG` | CC BY-SA 4.0 | 640x480 | 200 (image/jpeg) | https://thumb.wikimedia.org/wikipedia/commons/thumb/a/aa/Kadai_Paneer.JPG/960px-Kadai_Paneer.JPG |
| Kung Pao Chicken | `File:Kung_Pao_Chicken_With_Rice.jpg` | CC0 | 640x625 | 200 (image/jpeg) | https://thumb.wikimedia.org/wikipedia/commons/thumb/1/18/Kung_Pao_Chicken_With_Rice.jpg/960px-Kung_Pao_Chicken_With_Rice.jpg |
| Lemon Rice | `File:Lemon_rice.jpg` | CC BY-SA 4.0 | 640x480 | 200 (image/jpeg) | https://upload.wikimedia.org/wikipedia/commons/0/05/Lemon_rice.jpg |
| Masala Dosa | `File:Masala_Dosa.jpg` | CC BY-SA 2.0 | 640x480 | 200 (image/jpeg) | https://thumb.wikimedia.org/wikipedia/commons/thumb/f/f4/Masala_Dosa.jpg/960px-Masala_Dosa.jpg |
| Medu Vada | `File:Aesthetic_Medu_Vadai.jpg` | CC BY-SA 4.0 | 640x360 | 200 (image/jpeg) | https://thumb.wikimedia.org/wikipedia/commons/thumb/c/c9/Aesthetic_Medu_Vadai.jpg/960px-Aesthetic_Medu_Vadai.jpg |
| Millet Khichdi | `File:Khichdi_Kitchiri_Khichri_comfort_food_India.jpg` | CC BY 2.0 | 640x853 | 200 (image/jpeg) | https://upload.wikimedia.org/wikipedia/commons/4/43/Khichdi_Kitchiri_Khichri_comfort_food_India.jpg |
| Mutton Biryani | `File:Hyderabadi_Mutton_Biryani.jpg` | CC BY-SA 4.0 | 640x480 | 200 (image/jpeg) | https://thumb.wikimedia.org/wikipedia/commons/thumb/e/e8/Hyderabadi_Mutton_Biryani.jpg/960px-Hyderabadi_Mutton_Biryani.jpg |
| Mysore Masala Dosa | `File:Mysore_masala_dosa_(2912728481).jpg` | CC0 | 640x480 | 200 (image/jpeg) | https://thumb.wikimedia.org/wikipedia/commons/thumb/e/e3/Mysore_masala_dosa_%282912728481%29.jpg/960px-Mysore_masala_dosa_%282912728481%29.jpg |
| Paneer Biryani | `File:Paneer_Biriyani_02.jpg` | CC BY-SA 4.0 | 640x552 | 200 (image/jpeg) | https://thumb.wikimedia.org/wikipedia/commons/thumb/c/cc/Paneer_Biriyani_02.jpg/960px-Paneer_Biriyani_02.jpg |
| Paneer Butter Masala | `File:Paneer_butter_masala.jpg` | CC BY-SA 4.0 | 640x360 | 200 (image/jpeg) | https://thumb.wikimedia.org/wikipedia/commons/thumb/4/4e/Paneer_butter_masala.jpg/960px-Paneer_butter_masala.jpg |
| Paneer Tikka Salad | `File:Paneer_tikka.jpg` | CC BY-SA 4.0 | 640x480 | 200 (image/jpeg) | https://thumb.wikimedia.org/wikipedia/commons/thumb/f/f2/Paneer_tikka.jpg/960px-Paneer_tikka.jpg |
| Pani Puri | `File:Panipuri_with_green_chutney.jpg` | CC BY-SA 4.0 | 640x479 | 200 (image/jpeg) | https://thumb.wikimedia.org/wikipedia/commons/thumb/f/f1/Panipuri_with_green_chutney.jpg/960px-Panipuri_with_green_chutney.jpg |
| Pav Bhaji | `File:Pav_bhaji.png` | CC BY-SA 4.0 | 640x887 | 200 (image/png) | https://thumb.wikimedia.org/wikipedia/commons/thumb/7/7e/Pav_bhaji.png/960px-Pav_bhaji.png |
| Peanut Chikki | `File:Peanut_Chikki_With_Caramel.jpg` | CC BY-SA 4.0 | 640x1138 | 200 (image/jpeg) | https://thumb.wikimedia.org/wikipedia/commons/thumb/5/51/Peanut_Chikki_With_Caramel.jpg/960px-Peanut_Chikki_With_Caramel.jpg |
| Prawn Curry | `File:Goan_prawn_curry.jpg` | CC BY 3.0 | 640x480 | 200 (image/jpeg) | https://thumb.wikimedia.org/wikipedia/commons/thumb/1/14/Goan_prawn_curry.jpg/960px-Goan_prawn_curry.jpg |
| Quinoa Salad | `File:Quinoa_salad_(3329169850).jpg` | CC BY 2.0 | 640x524 | 200 (image/jpeg) | https://thumb.wikimedia.org/wikipedia/commons/thumb/c/c7/Quinoa_salad_%283329169850%29.jpg/960px-Quinoa_salad_%283329169850%29.jpg |
| Rasmalai | `File:Rasmalai,_Indian_Dessert.jpg` | CC BY-SA 4.0 | 640x480 | 200 (image/jpeg) | https://thumb.wikimedia.org/wikipedia/commons/thumb/5/5f/Rasmalai%2C_Indian_Dessert.jpg/960px-Rasmalai%2C_Indian_Dessert.jpg |
| Rava Upma | `File:Upma(Uppit).JPG` | CC BY-SA 4.0 | 640x427 | 200 (image/jpeg) | https://thumb.wikimedia.org/wikipedia/commons/thumb/7/7b/Upma%28Uppit%29.JPG/960px-Upma%28Uppit%29.JPG |
| Rogan Josh | `File:Rogan_Josh.JPG` | CC0 | 640x480 | 200 (image/jpeg) | https://thumb.wikimedia.org/wikipedia/commons/thumb/e/ee/Rogan_Josh.JPG/960px-Rogan_Josh.JPG |
| Schezwan Fried Rice | `File:Schezwan_fried_rice.jpg` | CC BY-SA 4.0 | 640x360 | 200 (image/jpeg) | https://thumb.wikimedia.org/wikipedia/commons/thumb/7/71/Schezwan_fried_rice.jpg/960px-Schezwan_fried_rice.jpg |
| Sprouts Chaat | `File:Sprouts_Salad.JPG` | CC BY-SA 4.0 | 640x427 | 200 (image/jpeg) | https://thumb.wikimedia.org/wikipedia/commons/thumb/5/50/Sprouts_Salad.JPG/960px-Sprouts_Salad.JPG |
| Vada Pav | `File:Vada_Pav.jpg` | CC BY 3.0 | 640x480 | 200 (image/jpeg) | https://upload.wikimedia.org/wikipedia/commons/6/63/Vada_Pav.jpg |
| Veg Dum Biryani | `File:Veg_biryani.jpg` | CC BY-SA 4.0 | 640x480 | 200 (image/jpeg) | https://thumb.wikimedia.org/wikipedia/commons/thumb/2/2f/Veg_biryani.jpg/960px-Veg_biryani.jpg |
| Veg Hakka Noodles | `File:Hakka_Noodles_tossed_with_Veggies.jpg` | CC BY-SA 4.0 | 640x853 | 200 (image/jpeg) | https://thumb.wikimedia.org/wikipedia/commons/thumb/3/39/Hakka_Noodles_tossed_with_Veggies.jpg/960px-Hakka_Noodles_tossed_with_Veggies.jpg |
| Veg Manchurian | `File:Vegetable_manchurian.jpg` | CC BY-SA 4.0 | 640x665 | 200 (image/jpeg) | https://thumb.wikimedia.org/wikipedia/commons/thumb/d/d0/Vegetable_manchurian.jpg/960px-Vegetable_manchurian.jpg |
| Veg Thali (Coastal) | `File:South_Indian_Thali_Cropped.jpg` | CC BY 2.0 | 640x395 | 200 (image/jpeg) | https://thumb.wikimedia.org/wikipedia/commons/thumb/9/98/South_Indian_Thali_Cropped.jpg/960px-South_Indian_Thali_Cropped.jpg |
