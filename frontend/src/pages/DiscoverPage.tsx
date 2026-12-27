import { useEffect, useState } from 'react';
import { Search, SlidersHorizontal } from 'lucide-react';
import { api } from '../lib/api';
import { useApp } from '../context/AppContext';
import type { Restaurant } from '../lib/types';
import { RestaurantCard } from '../components/RestaurantCard';

export function DiscoverPage() {
  const { city, meta } = useApp();
  const [query, setQuery] = useState('');
  const [cuisine, setCuisine] = useState('');
  const [minRating, setMinRating] = useState('');
  const [priceBand, setPriceBand] = useState('');
  const [openOnly, setOpenOnly] = useState(false);
  const [cityFilter, setCityFilter] = useState(city);
  const [restaurants, setRestaurants] = useState<Restaurant[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setCityFilter(city);
  }, [city]);

  useEffect(() => {
    setLoading(true);
    setError(null);
    const timer = setTimeout(() => {
      api
        .restaurants({
          query: query || undefined,
          city: cityFilter === 'All' ? undefined : cityFilter,
          cuisine: cuisine || undefined,
          min_rating: minRating ? Number(minRating) : undefined,
          price_band: priceBand ? Number(priceBand) : undefined,
          open_only: openOnly,
          limit: 60,
        })
        .then((res) => {
          setRestaurants(res.items);
          setTotal(res.total);
        })
        .catch((err) => {
          setError(err instanceof Error ? err.message : 'Failed to load restaurants');
        })
        .finally(() => setLoading(false));
    }, 180);
    return () => clearTimeout(timer);
  }, [query, cityFilter, cuisine, minRating, priceBand, openOnly]);

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
      <div className="mb-6">
        <h1 className="font-display text-3xl font-semibold text-ink sm:text-4xl">Discover restaurants</h1>
        <p className="mt-1 text-sm text-muted">
          Showing <strong>{total}</strong> restaurant(s) from the cleaned official catalog (R001–R120).
        </p>
      </div>

      <div className="mb-6 rounded-3xl border border-ink/10 bg-white p-4 shadow-card">
        <div className="grid gap-3 md:grid-cols-12">
          <div className="relative md:col-span-4">
            <Search className="absolute left-3.5 top-3 h-4 w-4 text-muted" />
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search name, cuisine, or ID (e.g. R001)..."
              className="w-full rounded-xl border border-ink/15 bg-cream py-2.5 pl-10 pr-3 text-sm outline-none focus:border-terracotta"
            />
          </div>

          <select
            value={cityFilter}
            onChange={(e) => setCityFilter(e.target.value)}
            className="rounded-xl border border-ink/15 bg-cream px-3 py-2.5 text-sm outline-none md:col-span-2"
          >
            <option value="All">All Cities</option>
            {(meta?.cities || ['Bengaluru', 'Mumbai', 'Delhi', 'Hyderabad', 'Chennai', 'Pune']).map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>

          <select
            value={cuisine}
            onChange={(e) => setCuisine(e.target.value)}
            className="rounded-xl border border-ink/15 bg-cream px-3 py-2.5 text-sm outline-none md:col-span-2"
          >
            <option value="">All Cuisines</option>
            {(meta?.cuisines || []).map((cu) => (
              <option key={cu} value={cu}>
                {cu}
              </option>
            ))}
          </select>

          <select
            value={minRating}
            onChange={(e) => setMinRating(e.target.value)}
            className="rounded-xl border border-ink/15 bg-cream px-3 py-2.5 text-sm outline-none md:col-span-2"
          >
            <option value="">Any Rating</option>
            <option value="4.5">4.5+ Stars</option>
            <option value="4.0">4.0+ Stars</option>
            <option value="3.5">3.5+ Stars</option>
          </select>

          <select
            value={priceBand}
            onChange={(e) => setPriceBand(e.target.value)}
            className="rounded-xl border border-ink/15 bg-cream px-3 py-2.5 text-sm outline-none md:col-span-2"
          >
            <option value="">Any Price</option>
            <option value="1">₹ Budget</option>
            <option value="2">₹₹ Moderate</option>
            <option value="3">₹₹₹ Premium</option>
          </select>
        </div>

        <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-ink/5 pt-3 text-xs">
          <label className="inline-flex items-center gap-2 cursor-pointer font-medium text-ink">
            <input
              type="checkbox"
              checked={openOnly}
              onChange={(e) => setOpenOnly(e.target.checked)}
              className="accent-cardamom h-4 w-4"
            />
            Open restaurants only
          </label>
          <button
            onClick={() => {
              setQuery('');
              setCuisine('');
              setMinRating('');
              setPriceBand('');
              setOpenOnly(false);
              setCityFilter('All');
            }}
            className="inline-flex items-center gap-1 font-medium text-muted hover:text-terracotta"
          >
            <SlidersHorizontal className="h-3.5 w-3.5" /> Reset filters
          </button>
        </div>
      </div>

      {loading ? (
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {[1, 2, 3, 4, 5, 6].map((n) => (
            <div key={n} className="h-72 animate-pulse rounded-3xl bg-parchment" />
          ))}
        </div>
      ) : error ? (
        <div className="rounded-3xl border border-red-200 bg-red-50 p-10 text-center text-sm text-red-900">
          {error}
        </div>
      ) : restaurants.length === 0 ? (
        <div className="rounded-3xl border border-ink/10 bg-white p-12 text-center text-muted">
          No restaurants match those filters.
        </div>
      ) : (
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {restaurants.map((r) => (
            <RestaurantCard key={r.id} restaurant={r} />
          ))}
        </div>
      )}
    </div>
  );
}
