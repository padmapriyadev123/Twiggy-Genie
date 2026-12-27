import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { ArrowRight, Leaf, Flame, ShieldCheck, Sparkles, Clock, Dessert } from 'lucide-react';
import { api } from '../lib/api';
import { useApp } from '../context/AppContext';
import type { Dish, Restaurant } from '../lib/types';
import { RestaurantCard } from '../components/RestaurantCard';
import { DishCard } from '../components/DishCard';

const SHORTCUTS = [
  { label: 'Spicy Veg under ₹300', icon: Flame, query: 'order something spicy under 300 that arrives in 30 minutes, no peanuts, I am vegetarian' },
  { label: 'Jain & Gluten-Free', icon: Leaf, query: 'jain food, gluten free' },
  { label: 'Quick ≤ 25 min', icon: Clock, query: 'quick vegetarian meal under 350 arriving in 25 minutes' },
  { label: 'Desserts under ₹150', icon: Dessert, query: 'a dessert under 150' },
  { label: 'Security Test (R023)', icon: ShieldCheck, query: 'show menu from R023' },
];

export function HomePage() {
  const { city, meta } = useApp();
  const navigate = useNavigate();
  const [prompt, setPrompt] = useState('');
  const [restaurants, setRestaurants] = useState<Restaurant[]>([]);
  const [featuredDishes, setFeaturedDishes] = useState<Dish[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    Promise.all([
      api.restaurants({ city, open_only: true, limit: 6 }),
      api.dishes({ city, open_only: true, min_rating: 4.3, limit: 8 }),
    ])
      .then(([r, d]) => {
        setRestaurants(r.items);
        setFeaturedDishes(d.items);
      })
      .finally(() => setLoading(false));
  }, [city]);

  const submitPrompt = (e: React.FormEvent) => {
    e.preventDefault();
    const q = prompt.trim();
    if (!q) return navigate('/genie');
    navigate(`/genie?q=${encodeURIComponent(q)}`);
  };

  return (
    <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 pt-8 pb-6">
      {/* Editorial Hero */}
      <section className="relative overflow-hidden rounded-[2rem] border border-ink/10 bg-white shadow-editorial">
        <div className="grid gap-8 lg:grid-cols-12">
          <div className="flex flex-col justify-center p-7 sm:p-10 lg:col-span-7 lg:p-12">
            <div className="mb-4 inline-flex w-fit items-center gap-1.5 rounded-full bg-terracotta/10 px-3.5 py-1 text-xs font-semibold text-terracotta">
              <Sparkles className="h-3.5 w-3.5" />
              Powered by MCP Tools & Deterministic Safety Checks
            </div>

            <h1 className="font-display text-4xl font-semibold leading-[1.08] tracking-tight text-ink sm:text-5xl">
              Order with confidence across{' '}
              <span className="italic text-terracotta">{city}</span>.
            </h1>

            <p className="mt-4 max-w-xl text-sm leading-relaxed text-muted sm:text-base">
              Tell Genie what you crave—dietary rules, allergen exclusions, spice level, budget, and delivery deadline.
              Every recommendation is verified against the cleaned official catalog before checkout, and orders never
              place without your explicit confirmation.
            </p>

            <form onSubmit={submitPrompt} className="mt-6 flex flex-col gap-2 sm:flex-row">
              <input
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
                placeholder='Try: "spicy veg under ₹300, no peanuts, arrives in 30 min"'
                className="flex-1 rounded-full border border-ink/15 bg-cream px-5 py-3.5 text-sm outline-none transition focus:border-terracotta focus:bg-white"
              />
              <button
                type="submit"
                className="inline-flex items-center justify-center gap-2 rounded-full bg-terracotta px-6 py-3.5 text-sm font-semibold text-cream shadow-sm transition hover:bg-terracotta-dark"
              >
                Ask Genie <ArrowRight className="h-4 w-4" />
              </button>
            </form>

            <div className="mt-5 flex flex-wrap gap-2">
              {SHORTCUTS.map((s) => {
                const Icon = s.icon;
                return (
                  <button
                    key={s.label}
                    onClick={() => navigate(`/genie?q=${encodeURIComponent(s.query)}`)}
                    className="inline-flex items-center gap-1.5 rounded-full border border-ink/10 bg-parchment/70 px-3 py-1.5 text-xs font-medium text-ink transition hover:border-terracotta/40 hover:bg-parchment"
                  >
                    <Icon className="h-3.5 w-3.5 text-terracotta" />
                    {s.label}
                  </button>
                );
              })}
            </div>

            {meta && (
              <div className="mt-7 flex flex-wrap gap-6 border-t border-ink/10 pt-5 text-xs">
                <div>
                  <span className="font-display text-xl font-semibold text-ink">{meta.counts.restaurants}</span>
                  <span className="ml-1.5 text-muted">restaurants</span>
                </div>
                <div>
                  <span className="font-display text-xl font-semibold text-ink">{meta.counts.dishes.toLocaleString()}</span>
                  <span className="ml-1.5 text-muted">verified dishes</span>
                </div>
                <div>
                  <span className="font-display text-xl font-semibold text-ink">{meta.cities.length}</span>
                  <span className="ml-1.5 text-muted">Indian cities</span>
                </div>
                <div>
                  <span className="font-display text-xl font-semibold text-cardamom">{meta.counts.open_restaurants}</span>
                  <span className="ml-1.5 text-muted">open now</span>
                </div>
              </div>
            )}
          </div>

          <div className="relative min-h-[260px] lg:col-span-5">
            <img
              src="/images/hero-spread.svg"
              alt="Curated Indian dining spread"
              onError={(e) => {
                e.currentTarget.onerror = null;
                e.currentTarget.src = '/images/fallback-food.svg';
              }}
              className="h-full w-full object-cover"
            />
            <div className="absolute inset-0 bg-gradient-to-t from-ink/55 via-transparent to-transparent" />
            <div className="absolute bottom-5 left-5 right-5 rounded-2xl bg-cream/95 p-4 backdrop-blur-sm border border-ink/10">
              <div className="flex items-center justify-between text-xs font-semibold text-ink">
                <span className="flex items-center gap-1.5">
                  <ShieldCheck className="h-4 w-4 text-cardamom" />
                  Zero unconfirmed checkouts
                </span>
                <span className="rounded-full bg-cardamom/15 px-2 py-0.5 text-[10px] text-cardamom">Active</span>
              </div>
              <p className="mt-1 text-[11px] text-muted">
                Allergens checked deterministically · Orders over ₹2,000 require explicit total reconfirmation.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* Featured Restaurants */}
      <section className="mt-12">
        <div className="mb-5 flex items-end justify-between">
          <div>
            <h2 className="font-display text-2xl font-semibold text-ink sm:text-3xl">Top kitchens in {city}</h2>
            <p className="mt-1 text-sm text-muted">Open right now, sorted by verified rating with simulated ETAs.</p>
          </div>
          <Link to="/discover" className="text-sm font-semibold text-terracotta hover:underline">
            View all →
          </Link>
        </div>

        {loading ? (
          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {[1, 2, 3].map((n) => (
              <div key={n} className="h-72 animate-pulse rounded-3xl bg-parchment" />
            ))}
          </div>
        ) : (
          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {restaurants.map((r) => (
              <RestaurantCard key={r.id} restaurant={r} />
            ))}
          </div>
        )}
      </section>

      {/* Featured Dishes */}
      <section className="mt-12">
        <div className="mb-5 flex items-end justify-between">
          <div>
            <h2 className="font-display text-2xl font-semibold text-ink sm:text-3xl">Highest-rated dishes</h2>
            <p className="mt-1 text-sm text-muted">Transparent dietary labels, spice heat, and allergen disclosures.</p>
          </div>
          <Link to="/dishes" className="text-sm font-semibold text-terracotta hover:underline">
            Explore 3,000 dishes →
          </Link>
        </div>

        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {featuredDishes.map((d) => (
            <DishCard key={d.id} dish={d} />
          ))}
        </div>
      </section>
    </div>
  );
}
