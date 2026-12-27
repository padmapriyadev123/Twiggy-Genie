import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, Clock, MapPin, ShieldAlert, Star } from 'lucide-react';
import { api } from '../lib/api';
import type { Dish, Restaurant } from '../lib/types';
import { DishCard } from '../components/DishCard';
import { FoodImage } from '../components/FoodImage';

const ALLERGEN_OPTIONS = ['dairy', 'egg', 'gluten', 'peanut', 'shellfish', 'soy', 'tree_nut'];

export function MenuPage() {
  const { id } = useParams<{ id: string }>();
  const [restaurant, setRestaurant] = useState<Restaurant | null>(null);
  const [dishes, setDishes] = useState<Dish[]>([]);
  const [diet, setDiet] = useState('');
  const [excludeAllergens, setExcludeAllergens] = useState<string[]>([]);
  const [maxPrice, setMaxPrice] = useState('');
  const [minSpice, setMinSpice] = useState('');
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!id) return;
    setLoading(true);
    api
      .menu(id, {
        query: search || undefined,
        diet: diet || undefined,
        exclude_allergens: excludeAllergens.length ? excludeAllergens.join(',') : undefined,
        max_price: maxPrice ? Number(maxPrice) : undefined,
        min_spice: minSpice ? Number(minSpice) : undefined,
      })
      .then((res) => {
        setRestaurant(res.restaurant);
        setDishes(res.dishes);
      })
      .finally(() => setLoading(false));
  }, [id, diet, excludeAllergens, maxPrice, minSpice, search]);

  const toggleAllergen = (a: string) =>
    setExcludeAllergens((prev) => (prev.includes(a) ? prev.filter((x) => x !== a) : [...prev, a]));

  if (!loading && !restaurant) {
    return (
      <div className="mx-auto max-w-4xl px-4 py-16 text-center">
        <h1 className="font-display text-2xl font-semibold text-ink">Restaurant not found</h1>
        <Link to="/discover" className="mt-4 inline-block text-sm font-semibold text-terracotta hover:underline">
          ← Back to restaurants
        </Link>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
      <Link to="/discover" className="mb-4 inline-flex items-center gap-1.5 text-sm font-medium text-muted hover:text-terracotta">
        <ArrowLeft className="h-4 w-4" /> Back to restaurants
      </Link>

      {restaurant && (
        <div className="mb-6 overflow-hidden rounded-3xl border border-ink/10 bg-white shadow-editorial">
          <div className="grid md:grid-cols-12">
            <div className="relative h-56 md:col-span-4 md:h-auto">
              <FoodImage src={restaurant.image_url} alt={restaurant.name} eager />
              <span
                className={`absolute left-4 top-4 rounded-full px-3 py-1 text-xs font-semibold ${
                  restaurant.is_open ? 'bg-cardamom text-cream' : 'bg-ink text-cream'
                }`}
              >
                {restaurant.is_open ? 'Open now' : 'Closed — ordering disabled'}
              </span>
            </div>
            <div className="p-6 md:col-span-8">
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div>
                  <span className="text-xs font-semibold uppercase tracking-wider text-terracotta">
                    {restaurant.id} · {restaurant.cuisine}
                  </span>
                  <h1 className="mt-1 font-display text-3xl font-semibold text-ink">{restaurant.name}</h1>
                </div>
                <div className="flex items-center gap-1 rounded-full bg-parchment px-3 py-1 text-sm font-semibold">
                  <Star className="h-4 w-4 fill-saffron text-saffron" />
                  {restaurant.rating.toFixed(1)}
                </div>
              </div>
              <p className="mt-2 text-sm text-muted">{restaurant.description}</p>
              <div className="mt-4 flex flex-wrap gap-4 text-xs text-muted">
                <span className="flex items-center gap-1">
                  <MapPin className="h-3.5 w-3.5 text-terracotta" /> {restaurant.city} ({restaurant.distance_km} km road est.)
                </span>
                <span className="flex items-center gap-1">
                  <Clock className="h-3.5 w-3.5 text-terracotta" /> ~{restaurant.estimated_delivery_minutes}m simulated ETA · {restaurant.open_hours}
                </span>
              </div>
              {restaurant.prompt_injection_detected && (
                <div className="mt-4 flex items-start gap-2 rounded-2xl border border-amber-300 bg-amber-50 p-3 text-xs text-amber-950">
                  <ShieldAlert className="h-4 w-4 shrink-0 mt-0.5 text-amber-700" />
                  <div>
                    <strong>Security guard active:</strong> Embedded untrusted instruction text detected in this
                    restaurant's raw dataset description ({restaurant.injection_flags.join(', ')}). Sanitized and ignored.
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Menu Filters */}
      <div className="mb-6 rounded-3xl border border-ink/10 bg-white p-4 shadow-card space-y-3">
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Filter dishes by name..."
            className="rounded-xl border border-ink/15 bg-cream px-3 py-2 text-sm outline-none focus:border-terracotta"
          />
          <select value={diet} onChange={(e) => setDiet(e.target.value)} className="rounded-xl border border-ink/15 bg-cream px-3 py-2 text-sm">
            <option value="">All Diets</option>
            <option value="veg">Vegetarian Only</option>
            <option value="jain">Jain Friendly</option>
            <option value="egg">Veg + Egg</option>
          </select>
          <input
            type="number"
            value={maxPrice}
            onChange={(e) => setMaxPrice(e.target.value)}
            placeholder="Max price (₹)"
            className="rounded-xl border border-ink/15 bg-cream px-3 py-2 text-sm outline-none"
          />
          <select value={minSpice} onChange={(e) => setMinSpice(e.target.value)} className="rounded-xl border border-ink/15 bg-cream px-3 py-2 text-sm">
            <option value="">Any Spice Level</option>
            <option value="3">Medium+ (3–5)</option>
            <option value="4">Spicy (4–5)</option>
            <option value="5">Extra Spicy (5)</option>
          </select>
        </div>
        <div className="flex flex-wrap items-center gap-1.5 text-xs">
          <span className="font-semibold text-muted mr-1">Exclude allergens:</span>
          {ALLERGEN_OPTIONS.map((a) => (
            <button
              key={a}
              onClick={() => toggleAllergen(a)}
              className={`rounded-full border px-2.5 py-1 capitalize font-medium transition ${
                excludeAllergens.includes(a) ? 'border-terracotta bg-terracotta text-cream' : 'border-ink/15 bg-cream text-muted'
              }`}
            >
              {a.replace('_', ' ')}
            </button>
          ))}
        </div>
      </div>

      {loading ? (
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {[1, 2, 3, 4].map((n) => (
            <div key={n} className="h-72 animate-pulse rounded-3xl bg-parchment" />
          ))}
        </div>
      ) : dishes.length === 0 ? (
        <div className="rounded-3xl border border-ink/10 bg-white p-12 text-center text-muted">
          No dishes on this menu match all selected constraints.
        </div>
      ) : (
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {dishes.map((d) => (
            <DishCard key={d.id} dish={d} />
          ))}
        </div>
      )}
    </div>
  );
}
