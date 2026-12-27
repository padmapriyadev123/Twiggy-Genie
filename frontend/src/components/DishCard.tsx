import { AlertTriangle, Clock, Flame, Plus, Star } from 'lucide-react';
import { Link } from 'react-router-dom';
import { useApp } from '../context/AppContext';
import type { Dish } from '../lib/types';
import { FoodImage } from './FoodImage';

export function DishCard({ dish, compact = false }: { dish: Dish; compact?: boolean }) {
  const { addDishToCart } = useApp();

  const dietBadge =
    dish.veg_type === 'veg'
      ? { label: dish.jain_friendly ? 'Jain · Veg' : 'Veg', cls: 'bg-cardamom/15 text-cardamom border-cardamom/25' }
      : dish.veg_type === 'egg'
        ? { label: 'Egg', cls: 'bg-amber-100 text-amber-900 border-amber-200' }
        : { label: 'Non-Veg', cls: 'bg-red-100 text-red-900 border-red-200' };

  return (
    <div className="group flex flex-col overflow-hidden rounded-3xl border border-ink/10 bg-white shadow-card transition hover:-translate-y-0.5 hover:shadow-editorial">
      {!compact && (
        <div className="relative h-40 w-full overflow-hidden bg-parchment">
          <FoodImage
            src={dish.image_url}
            alt={dish.name}
            className="transition duration-500 group-hover:scale-105"
          />
          <div className="absolute left-3 top-3 flex flex-wrap gap-1.5">
            <span className={`rounded-full border bg-white/95 px-2.5 py-0.5 text-[11px] font-semibold ${dietBadge.cls}`}>
              {dietBadge.label}
            </span>
            <span className="rounded-full bg-white/95 px-2 py-0.5 text-[10px] font-semibold text-muted">{dish.id}</span>
          </div>
          <div className="absolute bottom-2.5 right-2.5 flex items-center gap-1 rounded-full bg-ink/80 px-2.5 py-1 text-[11px] font-semibold text-cream">
            <Star className="h-3 w-3 fill-saffron text-saffron" />
            {dish.rating.toFixed(1)}
          </div>
        </div>
      )}

      <div className="flex flex-1 flex-col p-4">
        <div className="flex items-start justify-between gap-2">
          <div>
            <h4 className="font-display text-base font-semibold leading-snug text-ink">{dish.name}</h4>
            <Link
              to={`/restaurants/${dish.restaurant_id}`}
              className="mt-0.5 block text-xs text-muted hover:text-terracotta transition"
            >
              {dish.restaurant_name} · {dish.restaurant_city}
            </Link>
          </div>
          <div className="text-right shrink-0">
            <div className="text-base font-bold text-ink">₹{Math.round(dish.price)}</div>
            {dish.estimated_complete_total !== undefined && (
              <div className="text-[10px] text-muted" title="Includes 5% GST and delivery fee (free ≥ ₹499)">
                ~₹{Math.round(dish.estimated_complete_total)} total
              </div>
            )}
          </div>
        </div>

        <div className="mt-2.5 flex flex-wrap items-center gap-2 text-[11px] text-muted">
          <span className="inline-flex items-center gap-1 rounded-full bg-parchment px-2 py-0.5 font-medium">
            <Clock className="h-3 w-3" />
            {dish.eta_minutes ? `${dish.eta_minutes}m ETA` : `${dish.prep_minutes}m prep`}
          </span>
          <span className="inline-flex items-center gap-0.5 rounded-full bg-parchment px-2 py-0.5 font-medium">
            <Flame className={`h-3 w-3 ${dish.spice_level >= 4 ? 'text-terracotta' : 'text-saffron'}`} />
            Spice {dish.spice_level}/5
          </span>
          {compact && (
            <span className={`rounded-full border px-2 py-0.5 font-semibold ${dietBadge.cls}`}>{dietBadge.label}</span>
          )}
        </div>

        <div className="mt-2.5 text-[11px]">
          {dish.allergens.length > 0 ? (
            <div className="flex flex-wrap gap-1">
              <span className="text-muted">Allergens:</span>
              {dish.allergens.map((a) => (
                <span key={a} className="rounded-md bg-amber-50 px-1.5 py-0.5 font-medium capitalize text-amber-900 border border-amber-200/70">
                  {a.replace('_', ' ')}
                </span>
              ))}
            </div>
          ) : (
            <span className="inline-flex items-center gap-1 text-muted italic">
              <AlertTriangle className="h-3 w-3 text-saffron shrink-0" />
              No allergens listed (not certified allergen-free)
            </span>
          )}
        </div>

        <div className="mt-auto pt-3.5">
          <button
            disabled={!dish.restaurant_is_open}
            onClick={() => addDishToCart(dish.id, 1)}
            className="flex w-full items-center justify-center gap-1.5 rounded-xl bg-ink py-2 text-xs font-semibold text-cream transition hover:bg-terracotta disabled:cursor-not-allowed disabled:bg-ink/25 disabled:text-ink/50"
          >
            {dish.restaurant_is_open ? (
              <>
                <Plus className="h-3.5 w-3.5" /> Add to cart
              </>
            ) : (
              'Restaurant closed'
            )}
          </button>
        </div>
      </div>
    </div>
  );
}
