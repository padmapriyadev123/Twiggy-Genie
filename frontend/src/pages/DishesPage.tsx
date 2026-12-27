import { useEffect, useState } from 'react';
import { Search } from 'lucide-react';
import { api } from '../lib/api';
import { useApp } from '../context/AppContext';
import type { Dish } from '../lib/types';
import { DishCard } from '../components/DishCard';

const ALLERGEN_OPTIONS = ['dairy', 'egg', 'gluten', 'peanut', 'shellfish', 'soy', 'tree_nut'];

export function DishesPage() {
  const { city, meta } = useApp();
  const [query, setQuery] = useState('');
  const [cityFilter, setCityFilter] = useState(city);
  const [cuisine, setCuisine] = useState('');
  const [diet, setDiet] = useState('');
  const [maxPrice, setMaxPrice] = useState('');
  const [maxEta, setMaxEta] = useState('');
  const [minSpice, setMinSpice] = useState('');
  const [sortBy, setSortBy] = useState('rating');
  const [excludeAllergens, setExcludeAllergens] = useState<string[]>([]);
  const [dishes, setDishes] = useState<Dish[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setCityFilter(city);
  }, [city]);

  useEffect(() => {
    setLoading(true);
    setError(null);
    const t = setTimeout(() => {
      api
        .dishes({
          query: query || undefined,
          city: cityFilter === 'All' ? undefined : cityFilter,
          cuisine: cuisine || undefined,
          diet: diet || undefined,
          max_price: maxPrice ? Number(maxPrice) : undefined,
          max_eta_minutes: maxEta ? Number(maxEta) : undefined,
          min_spice: minSpice ? Number(minSpice) : undefined,
          exclude_allergens: excludeAllergens.length ? excludeAllergens.join(',') : undefined,
          sort_by: sortBy,
          open_only: true,
          limit: 32,
        })
        .then((res) => {
          setDishes(res.items);
          setTotal(res.total);
        })
        .catch((err) => {
          setError(err instanceof Error ? err.message : 'Failed to load dishes');
        })
        .finally(() => setLoading(false));
    }, 200);
    return () => clearTimeout(t);
  }, [query, cityFilter, cuisine, diet, maxPrice, maxEta, minSpice, sortBy, excludeAllergens]);

  const toggleAllergen = (a: string) =>
    setExcludeAllergens((prev) => (prev.includes(a) ? prev.filter((x) => x !== a) : [...prev, a]));

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
      <div className="mb-6">
        <h1 className="font-display text-3xl font-semibold text-ink sm:text-4xl">Explore dishes</h1>
        <p className="mt-1 text-sm text-muted">
          <strong>{total.toLocaleString()}</strong> eligible dish(es) pass your deterministic dietary, allergen, budget & ETA rules.
        </p>
      </div>

      <div className="mb-6 rounded-3xl border border-ink/10 bg-white p-4 shadow-card space-y-3">
        <div className="grid gap-3 md:grid-cols-12">
          <div className="relative md:col-span-2">
            <Search className="absolute left-3 top-2.5 h-4 w-4 text-muted" />
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Biryani, dosa, paneer..."
              className="w-full rounded-xl border border-ink/15 bg-cream py-2 pl-9 pr-3 text-sm outline-none focus:border-terracotta"
            />
          </div>
          <select value={cityFilter} onChange={(e) => setCityFilter(e.target.value)} className="rounded-xl border border-ink/15 bg-cream px-3 py-2 text-sm md:col-span-2">
            <option value="All">All Cities</option>
            {(meta?.cities || ['Bengaluru', 'Mumbai', 'Delhi', 'Hyderabad', 'Chennai', 'Pune']).map((c) => (
              <option key={c} value={c}>{c}</option>
            ))}
          </select>
          <select value={cuisine} onChange={(e) => setCuisine(e.target.value)} className="rounded-xl border border-ink/15 bg-cream px-3 py-2 text-sm md:col-span-2">
            <option value="">All Cuisines</option>
            {(meta?.cuisines || []).map((cu) => (
              <option key={cu} value={cu}>{cu}</option>
            ))}
          </select>
          <select value={diet} onChange={(e) => setDiet(e.target.value)} className="rounded-xl border border-ink/15 bg-cream px-3 py-2 text-sm md:col-span-1">
            <option value="">All Diets</option>
            <option value="veg">Vegetarian</option>
            <option value="jain">Jain Friendly</option>
            <option value="egg">Veg + Egg</option>
          </select>
          <input
            type="number"
            value={maxPrice}
            onChange={(e) => setMaxPrice(e.target.value)}
            placeholder="Max ₹"
            className="rounded-xl border border-ink/15 bg-cream px-3 py-2 text-sm outline-none md:col-span-1"
          />
          <input
            type="number"
            value={maxEta}
            onChange={(e) => setMaxEta(e.target.value)}
            placeholder="ETA ≤ min"
            className="rounded-xl border border-ink/15 bg-cream px-3 py-2 text-sm outline-none md:col-span-2"
          />
          <select value={sortBy} onChange={(e) => setSortBy(e.target.value)} className="rounded-xl border border-ink/15 bg-cream px-3 py-2 text-sm md:col-span-2">
            <option value="rating">Highest Rated</option>
            <option value="price_asc">Price: Low to High</option>
            <option value="eta_asc">Fastest ETA</option>
            <option value="spice_desc">Spiciest First</option>
          </select>
        </div>
        <div className="flex flex-wrap items-center gap-1.5 text-xs">
          <span className="font-semibold text-muted mr-1">Exclude allergens:</span>
          {ALLERGEN_OPTIONS.map((a) => (
            <button
              key={a}
              onClick={() => toggleAllergen(a)}
              className={`rounded-full border px-2.5 py-1 capitalize font-medium ${
                excludeAllergens.includes(a) ? 'border-terracotta bg-terracotta text-cream' : 'border-ink/15 bg-cream text-muted'
              }`}
            >
              {a.replace('_', ' ')}
            </button>
          ))}
          <select value={minSpice} onChange={(e) => setMinSpice(e.target.value)} className="ml-auto rounded-full border border-ink/15 bg-cream px-3 py-1 text-xs">
            <option value="">Any Spice</option>
            <option value="3">Medium+ (3–5)</option>
            <option value="4">Spicy (4–5)</option>
          </select>
        </div>
      </div>

      {loading ? (
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {[1, 2, 3, 4, 5, 6, 7, 8].map((n) => (
            <div key={n} className="h-72 animate-pulse rounded-3xl bg-parchment" />
          ))}
        </div>
      ) : error ? (
        <div className="rounded-3xl border border-red-200 bg-red-50 p-10 text-center text-sm text-red-900">
          {error}
        </div>
      ) : dishes.length === 0 ? (
        <div className="rounded-3xl border border-ink/10 bg-white p-12 text-center text-muted">
          No eligible dishes found. Try relaxing a soft constraint like max price or ETA.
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
