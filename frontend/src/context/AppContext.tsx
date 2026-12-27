import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { api, ApiError, getStoredToken, setStoredToken } from '../lib/api';
import type { Cart, CatalogMeta, User } from '../lib/types';

interface Toast {
  id: number;
  message: string;
  tone: 'info' | 'success' | 'error' | 'warning';
}

interface AppContextValue {
  user: User | null;
  authLoading: boolean;
  meta: CatalogMeta | null;
  city: string;
  setCity: (city: string) => void;
  cart: Cart | null;
  cartOpen: boolean;
  setCartOpen: (open: boolean) => void;
  authModalOpen: boolean;
  setAuthModalOpen: (open: boolean) => void;
  loginWithToken: (token: string, user: User) => Promise<void>;
  logout: () => void;
  refreshCart: () => Promise<void>;
  refreshUser: () => Promise<void>;
  addDishToCart: (dishId: string, quantity?: number) => Promise<boolean>;
  toast: (message: string, tone?: Toast['tone']) => void;
  toasts: Toast[];
}

const AppContext = createContext<AppContextValue | undefined>(undefined);

export function AppProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [authLoading, setAuthLoading] = useState(true);
  const [meta, setMeta] = useState<CatalogMeta | null>(null);
  const [city, setCityState] = useState('Bengaluru');
  const [cart, setCart] = useState<Cart | null>(null);
  const [cartOpen, setCartOpen] = useState(false);
  const [authModalOpen, setAuthModalOpen] = useState(false);
  const [toasts, setToasts] = useState<Toast[]>([]);

  const toast = useCallback((message: string, tone: Toast['tone'] = 'info') => {
    const id = Date.now() + Math.random();
    setToasts((prev) => [...prev.slice(-3), { id, message, tone }]);
    setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, 3600);
  }, []);

  const setCity = useCallback((next: string) => {
    setCityState(next);
  }, []);

  const refreshCart = useCallback(async () => {
    if (!getStoredToken()) {
      setCart(null);
      return;
    }
    try {
      const c = await api.getCart();
      setCart(c);
    } catch {
      setCart(null);
    }
  }, []);

  const refreshUser = useCallback(async () => {
    if (!getStoredToken()) {
      setUser(null);
      setAuthLoading(false);
      return;
    }
    try {
      const me = await api.me();
      setUser(me);
      if (me.profile?.city) setCityState(me.profile.city);
      await refreshCart();
    } catch {
      setStoredToken(null);
      setUser(null);
      setCart(null);
    } finally {
      setAuthLoading(false);
    }
  }, [refreshCart]);

  useEffect(() => {
    api.meta().then(setMeta).catch(() => {});
    refreshUser();
  }, [refreshUser]);

  const loginWithToken = useCallback(
    async (token: string, nextUser: User) => {
      setStoredToken(token);
      setUser(nextUser);
      if (nextUser.profile?.city) setCityState(nextUser.profile.city);
      setAuthModalOpen(false);
      await refreshCart();
      toast(`Signed in as ${nextUser.full_name}`, 'success');
    },
    [refreshCart, toast]
  );

  const logout = useCallback(() => {
    setStoredToken(null);
    setUser(null);
    setCart(null);
    setCartOpen(false);
    toast('Signed out', 'info');
  }, [toast]);

  const addDishToCart = useCallback(
    async (dishId: string, quantity = 1): Promise<boolean> => {
      if (!user) {
        setAuthModalOpen(true);
        toast('Please sign in or pick a demo account to add items to your cart.', 'warning');
        return false;
      }
      try {
        const updated = await api.addToCart(dishId, quantity, false);
        setCart(updated);
        toast(`Added to cart (${updated.item_count} item${updated.item_count === 1 ? '' : 's'})`, 'success');
        return true;
      } catch (err) {
        if (err instanceof ApiError && err.code === 'RESTAURANT_CONFLICT') {
          const replace = window.confirm(`${err.message}\n\nReplace your current cart?`);
          if (replace) {
            try {
              const updated = await api.addToCart(dishId, quantity, true);
              setCart(updated);
              toast('Replaced cart with new restaurant item.', 'success');
              return true;
            } catch (e2) {
              toast(e2 instanceof Error ? e2.message : 'Failed to replace cart', 'error');
              return false;
            }
          }
          return false;
        }
        toast(err instanceof Error ? err.message : 'Could not add item to cart', 'error');
        return false;
      }
    },
    [user, toast]
  );

  return (
    <AppContext.Provider
      value={{
        user,
        authLoading,
        meta,
        city,
        setCity,
        cart,
        cartOpen,
        setCartOpen,
        authModalOpen,
        setAuthModalOpen,
        loginWithToken,
        logout,
        refreshCart,
        refreshUser,
        addDishToCart,
        toast,
        toasts,
      }}
    >
      {children}
    </AppContext.Provider>
  );
}

export function useApp(): AppContextValue {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error('useApp must be used inside AppProvider');
  return ctx;
}
