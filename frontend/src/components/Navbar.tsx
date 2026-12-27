import React, { useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { MapPin, ShoppingBag, Sparkles, User, LogOut, Menu, X } from 'lucide-react';
import { useApp } from '../context/AppContext';

const CITIES = ['Bengaluru', 'Mumbai', 'Delhi', 'Hyderabad', 'Chennai', 'Pune'];

export function Navbar() {
  const { user, city, setCity, cart, setCartOpen, setAuthModalOpen, logout } = useApp();
  const location = useLocation();
  const [mobileOpen, setMobileOpen] = useState(false);

  const links = [
    { to: '/', label: 'Home' },
    { to: '/discover', label: 'Restaurants' },
    { to: '/dishes', label: 'Dishes' },
    { to: '/genie', label: 'Genie AI', highlight: true },
    { to: '/orders', label: 'Orders' },
  ];

  const isActive = (to: string) => (to === '/' ? location.pathname === '/' : location.pathname.startsWith(to));

  return (
    <header className="sticky top-0 z-40 border-b border-ink/10 bg-cream/90 backdrop-blur-md">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
        <div className="flex items-center gap-6">
          <Link to="/" className="flex items-center gap-2.5 group">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-terracotta text-cream shadow-sm transition group-hover:bg-terracotta-dark">
              <Sparkles className="h-4.5 w-4.5" />
            </div>
            <div className="leading-tight">
              <span className="font-display text-lg font-semibold tracking-tight text-ink">Twiggy Genie</span>
              <span className="hidden sm:block text-[10px] font-medium uppercase tracking-[0.14em] text-muted">
                AI Culinary Concierge
              </span>
            </div>
          </Link>

          <div className="hidden md:flex items-center gap-1.5 rounded-full border border-ink/10 bg-white px-3 py-1.5 text-xs font-medium text-ink shadow-sm">
            <MapPin className="h-3.5 w-3.5 text-terracotta" />
            <select
              aria-label="Select city"
              value={city}
              onChange={(e) => setCity(e.target.value)}
              className="bg-transparent pr-1 font-medium text-ink outline-none cursor-pointer"
            >
              {CITIES.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
          </div>
        </div>

        <nav className="hidden lg:flex items-center gap-1">
          {links.map((lk) => (
            <Link
              key={lk.to}
              to={lk.to}
              className={`flex items-center gap-1.5 rounded-full px-3.5 py-2 text-sm font-medium transition ${
                isActive(lk.to)
                  ? lk.highlight
                    ? 'bg-terracotta text-cream'
                    : 'bg-ink text-cream'
                  : lk.highlight
                    ? 'text-terracotta hover:bg-terracotta/10'
                    : 'text-ink/80 hover:bg-parchment hover:text-ink'
              }`}
            >
              {lk.highlight && <Sparkles className="h-3.5 w-3.5" />}
              {lk.label}
            </Link>
          ))}
        </nav>

        <div className="flex items-center gap-2.5">
          <button
            onClick={() => setCartOpen(true)}
            className="relative flex items-center gap-2 rounded-full border border-ink/15 bg-white px-3.5 py-2 text-sm font-medium text-ink shadow-sm transition hover:border-terracotta/40 hover:bg-parchment/50"
          >
            <ShoppingBag className="h-4 w-4 text-terracotta" />
            <span className="hidden sm:inline">Cart</span>
            {cart && cart.item_count > 0 && (
              <span className="flex h-5 min-w-5 items-center justify-center rounded-full bg-terracotta px-1.5 text-[11px] font-semibold text-cream">
                {cart.item_count}
              </span>
            )}
          </button>

          {user ? (
            <div className="hidden sm:flex items-center gap-2">
              <div className="flex items-center gap-2 rounded-full bg-parchment px-3 py-1.5 text-xs">
                <User className="h-3.5 w-3.5 text-ink/70" />
                <span className="max-w-[140px] truncate font-medium text-ink">{user.full_name.split(' (')[0]}</span>
                <span className="rounded-full bg-cardamom/15 px-2 py-0.5 text-[10px] font-semibold uppercase text-cardamom">
                  {user.profile.diet}
                </span>
              </div>
              <button
                onClick={logout}
                title="Sign out"
                className="flex h-9 w-9 items-center justify-center rounded-full border border-ink/10 bg-white text-muted transition hover:border-terracotta/40 hover:text-terracotta"
              >
                <LogOut className="h-4 w-4" />
              </button>
            </div>
          ) : (
            <button
              onClick={() => setAuthModalOpen(true)}
              className="rounded-full bg-ink px-4 py-2 text-sm font-medium text-cream transition hover:bg-terracotta"
            >
              Sign in
            </button>
          )}

          <button
            onClick={() => setMobileOpen((o) => !o)}
            className="flex h-9 w-9 items-center justify-center rounded-full border border-ink/10 bg-white lg:hidden"
            aria-label="Toggle menu"
          >
            {mobileOpen ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
          </button>
        </div>
      </div>

      {mobileOpen && (
        <div className="border-t border-ink/10 bg-cream px-4 pb-4 pt-2 lg:hidden">
          <div className="mb-2 flex items-center gap-2 rounded-xl border border-ink/10 bg-white px-3 py-2 text-sm">
            <MapPin className="h-4 w-4 text-terracotta" />
            <select value={city} onChange={(e) => setCity(e.target.value)} className="flex-1 bg-transparent outline-none">
              {CITIES.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
          </div>
          <div className="flex flex-col gap-1">
            {links.map((lk) => (
              <Link
                key={lk.to}
                to={lk.to}
                onClick={() => setMobileOpen(false)}
                className={`rounded-xl px-3 py-2 text-sm font-medium ${
                  isActive(lk.to) ? 'bg-ink text-cream' : 'text-ink hover:bg-parchment'
                }`}
              >
                {lk.label}
              </Link>
            ))}
          </div>
          {user && (
            <button
              onClick={() => {
                logout();
                setMobileOpen(false);
              }}
              className="mt-2 w-full rounded-xl border border-ink/15 py-2 text-sm font-medium text-terracotta"
            >
              Sign out ({user.email})
            </button>
          )}
        </div>
      )}
    </header>
  );
}
