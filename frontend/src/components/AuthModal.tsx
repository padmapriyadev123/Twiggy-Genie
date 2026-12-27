import React, { useEffect, useState } from 'react';
import { X, ShieldCheck, Sparkles } from 'lucide-react';
import { api } from '../lib/api';
import { useApp } from '../context/AppContext';
import type { DemoAccount } from '../lib/types';

const ALLERGEN_OPTIONS = ['dairy', 'egg', 'gluten', 'peanut', 'shellfish', 'soy', 'tree_nut'];
const CITIES = ['Bengaluru', 'Mumbai', 'Delhi', 'Hyderabad', 'Chennai', 'Pune'];

export function AuthModal() {
  const { authModalOpen, setAuthModalOpen, loginWithToken, toast } = useApp();
  const [mode, setMode] = useState<'login' | 'register'>('login');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [fullName, setFullName] = useState('');
  const [city, setCity] = useState('Bengaluru');
  const [diet, setDiet] = useState('veg');
  const [allergens, setAllergens] = useState<string[]>([]);
  const [demoAccounts, setDemoAccounts] = useState<DemoAccount[]>([]);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (authModalOpen) {
      api.demoAccounts().then((res) => setDemoAccounts(res.accounts)).catch(() => {});
    }
  }, [authModalOpen]);

  if (!authModalOpen) return null;

  const toggleAllergen = (a: string) => {
    setAllergens((prev) => (prev.includes(a) ? prev.filter((x) => x !== a) : [...prev, a]));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      if (mode === 'login') {
        const res = await api.login(email, password);
        await loginWithToken(res.access_token, res.user);
      } else {
        const res = await api.register({ email, password, full_name: fullName, city, diet, allergens });
        await loginWithToken(res.access_token, res.user);
      }
    } catch (err) {
      toast(err instanceof Error ? err.message : 'Authentication failed', 'error');
    } finally {
      setSubmitting(false);
    }
  };

  const handleDemoLogin = async (acct: DemoAccount) => {
    setSubmitting(true);
    try {
      const res = await api.demoLogin(acct.email);
      await loginWithToken(res.access_token, res.user);
    } catch (err) {
      toast(err instanceof Error ? err.message : 'Demo login failed', 'error');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-ink/50 p-4 backdrop-blur-sm">
      <div className="relative w-full max-w-lg rounded-3xl border border-ink/10 bg-cream p-6 shadow-editorial sm:p-8 max-h-[92vh] overflow-y-auto">
        <button
          onClick={() => setAuthModalOpen(false)}
          className="absolute right-5 top-5 flex h-8 w-8 items-center justify-center rounded-full bg-parchment text-muted hover:text-ink"
          aria-label="Close modal"
        >
          <X className="h-4 w-4" />
        </button>

        <div className="mb-5">
          <div className="mb-2 inline-flex items-center gap-1.5 rounded-full bg-terracotta/10 px-3 py-1 text-xs font-semibold text-terracotta">
            <Sparkles className="h-3.5 w-3.5" />
            Personalized & Safe Ordering
          </div>
          <h2 className="font-display text-2xl font-semibold text-ink">
            {mode === 'login' ? 'Welcome back to Twiggy Genie' : 'Create your culinary profile'}
          </h2>
          <p className="mt-1 text-sm text-muted">
            Your dietary rules, allergen exclusions, cart, and order history stay isolated per account.
          </p>
        </div>

        <div className="mb-5 grid grid-cols-2 rounded-full bg-parchment p-1 text-sm font-medium">
          <button
            type="button"
            onClick={() => setMode('login')}
            className={`rounded-full py-2 transition ${mode === 'login' ? 'bg-white text-ink shadow-sm' : 'text-muted'}`}
          >
            Sign in
          </button>
          <button
            type="button"
            onClick={() => setMode('register')}
            className={`rounded-full py-2 transition ${mode === 'register' ? 'bg-white text-ink shadow-sm' : 'text-muted'}`}
          >
            Create account
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-3.5">
          {mode === 'register' && (
            <div>
              <label className="mb-1 block text-xs font-semibold text-ink/80">Full Name</label>
              <input
                required
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder="Priya Nair"
                className="w-full rounded-xl border border-ink/15 bg-white px-3.5 py-2.5 text-sm outline-none focus:border-terracotta"
              />
            </div>
          )}

          <div>
            <label className="mb-1 block text-xs font-semibold text-ink/80">Email</label>
            <input
              required
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@example.com"
              className="w-full rounded-xl border border-ink/15 bg-white px-3.5 py-2.5 text-sm outline-none focus:border-terracotta"
            />
          </div>

          <div>
            <label className="mb-1 block text-xs font-semibold text-ink/80">Password</label>
            <input
              required
              type="password"
              minLength={6}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Min 6 characters"
              className="w-full rounded-xl border border-ink/15 bg-white px-3.5 py-2.5 text-sm outline-none focus:border-terracotta"
            />
          </div>

          {mode === 'register' && (
            <>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="mb-1 block text-xs font-semibold text-ink/80">City</label>
                  <select
                    value={city}
                    onChange={(e) => setCity(e.target.value)}
                    className="w-full rounded-xl border border-ink/15 bg-white px-3 py-2.5 text-sm outline-none focus:border-terracotta"
                  >
                    {CITIES.map((c) => (
                      <option key={c} value={c}>
                        {c}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-ink/80">Dietary Preference</label>
                  <select
                    value={diet}
                    onChange={(e) => setDiet(e.target.value)}
                    className="w-full rounded-xl border border-ink/15 bg-white px-3 py-2.5 text-sm outline-none focus:border-terracotta"
                  >
                    <option value="veg">Vegetarian</option>
                    <option value="jain">Jain</option>
                    <option value="egg">Eggetarian</option>
                    <option value="nonveg">Non-Vegetarian</option>
                  </select>
                </div>
              </div>
              <div>
                <label className="mb-1.5 block text-xs font-semibold text-ink/80">Allergens to Exclude</label>
                <div className="flex flex-wrap gap-1.5">
                  {ALLERGEN_OPTIONS.map((a) => (
                    <button
                      type="button"
                      key={a}
                      onClick={() => toggleAllergen(a)}
                      className={`rounded-full px-3 py-1 text-xs font-medium capitalize border transition ${
                        allergens.includes(a)
                          ? 'border-terracotta bg-terracotta text-cream'
                          : 'border-ink/15 bg-white text-muted hover:border-ink/30'
                      }`}
                    >
                      {a.replace('_', ' ')}
                    </button>
                  ))}
                </div>
              </div>
            </>
          )}

          <button
            disabled={submitting}
            type="submit"
            className="w-full rounded-xl bg-terracotta py-2.5 text-sm font-semibold text-cream shadow-sm transition hover:bg-terracotta-dark disabled:opacity-60"
          >
            {submitting ? 'Please wait...' : mode === 'login' ? 'Sign in' : 'Create account'}
          </button>
        </form>

        {demoAccounts.length > 0 && (
          <div className="mt-6 border-t border-ink/10 pt-5">
            <div className="mb-2.5 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-muted">
              <ShieldCheck className="h-3.5 w-3.5 text-cardamom" />
              Quick Demo Personas (Development Only)
            </div>
            <div className="grid gap-2">
              {demoAccounts.map((acct) => (
                <button
                  key={acct.email}
                  disabled={submitting}
                  type="button"
                  onClick={() => handleDemoLogin(acct)}
                  className="flex items-center justify-between rounded-2xl border border-ink/10 bg-white px-4 py-2.5 text-left transition hover:border-terracotta/40 hover:bg-parchment/60"
                >
                  <div>
                    <div className="text-sm font-semibold text-ink">{acct.label}</div>
                    <div className="text-xs text-muted">{acct.summary}</div>
                  </div>
                  <span className="rounded-full bg-parchment px-2.5 py-1 text-[11px] font-semibold text-terracotta">
                    Use →
                  </span>
                </button>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
