import { Link } from 'react-router-dom';
import { Clock, MapPin, ShieldAlert, Star } from 'lucide-react';
import type { Restaurant } from '../lib/types';
import { FoodImage } from './FoodImage';

export function RestaurantCard({ restaurant }: { restaurant: Restaurant }) {
  const priceMarks = '₹'.repeat(Math.max(1, Math.min(4, restaurant.price_band)));

  return (
    <Link
      to={`/restaurants/${restaurant.id}`}
      className="group flex flex-col overflow-hidden rounded-3xl border border-ink/10 bg-white shadow-card transition hover:-translate-y-0.5 hover:shadow-editorial"
    >
      <div className="relative h-44 w-full overflow-hidden bg-parchment">
        <FoodImage
          src={restaurant.image_url}
          alt={restaurant.name}
          className={`transition duration-500 group-hover:scale-105 ${
            !restaurant.is_open ? 'grayscale opacity-75' : ''
          }`}
        />
        <div className="absolute left-3 top-3 flex items-center gap-1.5">
          <span
            className={`rounded-full px-2.5 py-1 text-[11px] font-semibold shadow-sm ${
              restaurant.is_open ? 'bg-cardamom text-cream' : 'bg-ink/85 text-cream'
            }`}
          >
            {restaurant.is_open ? 'Open now' : 'Closed'}
          </span>
          <span className="rounded-full bg-white/95 px-2.5 py-1 text-[11px] font-semibold text-ink shadow-sm">
            {restaurant.id}
          </span>
        </div>
        {restaurant.prompt_injection_detected && (
          <div
            title="Raw dataset description contained an untrusted directive; sanitized by Twiggy Genie security layer."
            className="absolute right-3 top-3 flex items-center gap-1 rounded-full bg-amber-100/95 px-2 py-1 text-[10px] font-semibold text-amber-900 shadow-sm"
          >
            <ShieldAlert className="h-3 w-3" />
            Sanitized
          </div>
        )}
      </div>

      <div className="flex flex-1 flex-col p-4">
        <div className="flex items-start justify-between gap-2">
          <h3 className="font-display text-lg font-semibold leading-snug text-ink group-hover:text-terracotta transition">
            {restaurant.name}
          </h3>
          <div className="flex shrink-0 items-center gap-1 rounded-full bg-parchment px-2 py-0.5 text-xs font-semibold text-ink">
            <Star className="h-3 w-3 fill-saffron text-saffron" />
            {restaurant.rating.toFixed(1)}
          </div>
        </div>

        <p className="mt-1 text-xs font-medium text-terracotta">
          {restaurant.cuisine} · {priceMarks}
        </p>
        <p className="mt-1.5 line-clamp-2 text-xs text-muted">{restaurant.description}</p>

        <div className="mt-auto flex items-center justify-between border-t border-ink/5 pt-3 text-xs text-muted">
          <span className="flex items-center gap-1">
            <MapPin className="h-3.5 w-3.5" />
            {restaurant.city}
          </span>
          <span className="flex items-center gap-1">
            <Clock className="h-3.5 w-3.5" />
            ~{restaurant.estimated_delivery_minutes} min · {restaurant.open_hours}
          </span>
        </div>
      </div>
    </Link>
  );
}
