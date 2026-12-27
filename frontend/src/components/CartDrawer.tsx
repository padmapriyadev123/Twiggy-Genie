import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { AlertTriangle, CheckCircle2, Clock, MapPin, Minus, Plus, ShieldCheck, ShoppingBag, Trash2, X } from 'lucide-react';
import { api } from '../lib/api';
import { useApp } from '../context/AppContext';
import type { ConfirmationPreview } from '../lib/types';

export function CartDrawer() {
  const { user, cart, cartOpen, setCartOpen, setAuthModalOpen, refreshCart, toast } = useApp();
  const navigate = useNavigate();
  const [address, setAddress] = useState('');
  const [confirmation, setConfirmation] = useState<ConfirmationPreview | null>(null);
  const [highValueChecked, setHighValueChecked] = useState(false);
  const [busy, setBusy] = useState(false);

  if (!cartOpen) return null;

  const handleQty = async (itemId: number, nextQty: number) => {
    setBusy(true);
    setConfirmation(null);
    setHighValueChecked(false);
    try {
      await api.updateCartItem(itemId, nextQty);
      await refreshCart();
    } catch (err) {
      toast(err instanceof Error ? err.message : 'Failed to update quantity', 'error');
    } finally {
      setBusy(false);
    }
  };

  const handleClear = async () => {
    setBusy(true);
    setConfirmation(null);
    try {
      await api.clearCart();
      await refreshCart();
      toast('Cart cleared', 'info');
    } finally {
      setBusy(false);
    }
  };

  const handlePrepareCheckout = async () => {
    setBusy(true);
    setHighValueChecked(false);
    try {
      const preview = await api.prepareCheckout(address.trim() || undefined);
      setConfirmation(preview);
      await refreshCart();
    } catch (err) {
      toast(err instanceof Error ? err.message : 'Could not prepare checkout', 'error');
    } finally {
      setBusy(false);
    }
  };

  const handlePlaceOrder = async () => {
    if (!confirmation) return;
    setBusy(true);
    try {
      const order = await api.placeOrder({
        confirmation_id: confirmation.confirmation_id,
        confirmed: true,
        reconfirm_high_value: confirmation.requires_high_value_reconfirm ? highValueChecked : false,
      });
      setConfirmation(null);
      setHighValueChecked(false);
      setCartOpen(false);
      await refreshCart();
      toast(`Order ${order.id} placed!`, 'success');
      navigate('/orders');
    } catch (err) {
      toast(err instanceof Error ? err.message : 'Order failed', 'error');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-ink/40 backdrop-blur-xs">
      <div className="flex h-full w-full max-w-md flex-col bg-cream shadow-2xl">
        <div className="flex items-center justify-between border-b border-ink/10 px-5 py-4">
          <div className="flex items-center gap-2">
            <ShoppingBag className="h-5 w-5 text-terracotta" />
            <h2 className="font-display text-xl font-semibold text-ink">Your Cart</h2>
          </div>
          <button
            onClick={() => {
              setConfirmation(null);
              setCartOpen(false);
            }}
            className="flex h-8 w-8 items-center justify-center rounded-full bg-parchment text-muted hover:text-ink"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto px-5 py-4 scrollbar-thin">
          {!user ? (
            <div className="mt-16 text-center">
              <ShoppingBag className="mx-auto mb-3 h-10 w-10 text-muted/50" />
              <p className="text-sm font-medium text-ink">Sign in to save your persistent cart</p>
              <button
                onClick={() => {
                  setCartOpen(false);
                  setAuthModalOpen(true);
                }}
                className="mt-4 rounded-full bg-terracotta px-5 py-2 text-sm font-semibold text-cream"
              >
                Sign in / Demo Account
              </button>
            </div>
          ) : !cart || cart.items.length === 0 ? (
            <div className="mt-16 text-center">
              <ShoppingBag className="mx-auto mb-3 h-10 w-10 text-muted/50" />
              <p className="text-sm font-medium text-ink">Your cart is empty</p>
              <p className="mt-1 text-xs text-muted">Explore dishes or ask Genie AI for safe recommendations.</p>
            </div>
          ) : (
            <div className="space-y-4">
              {cart.restaurant && (
                <div className="rounded-2xl border border-ink/10 bg-white p-3.5">
                  <div className="flex items-center justify-between">
                    <div>
                      <div className="font-display text-base font-semibold text-ink">{cart.restaurant.name}</div>
                      <div className="text-xs text-muted">
                        {cart.restaurant.cuisine} · {cart.restaurant.city}
                      </div>
                    </div>
                    <button onClick={handleClear} className="text-xs font-medium text-terracotta hover:underline">
                      Clear
                    </button>
                  </div>
                  {cart.eta && (
                    <div className="mt-2 flex items-center gap-1.5 text-xs text-cardamom font-medium">
                      <Clock className="h-3.5 w-3.5" />
                      Est. {cart.eta.eta_minutes} min ({cart.eta.prep_minutes}m prep + {cart.eta.travel_minutes}m travel)
                    </div>
                  )}
                </div>
              )}

              <div className="space-y-2.5">
                {cart.items.map((item) => (
                  <div key={item.id} className="rounded-2xl border border-ink/10 bg-white p-3">
                    <div className="flex items-center justify-between gap-2">
                      <div className="min-w-0">
                        <div className="truncate text-sm font-semibold text-ink">{item.dish_name}</div>
                        <div className="text-xs text-muted">₹{item.unit_price.toFixed(0)} each</div>
                      </div>
                      <div className="flex items-center gap-1.5">
                        <button
                          disabled={busy}
                          onClick={() => handleQty(item.id, item.quantity - 1)}
                          className="flex h-7 w-7 items-center justify-center rounded-full border border-ink/15 hover:bg-parchment"
                        >
                          {item.quantity === 1 ? <Trash2 className="h-3.5 w-3.5 text-terracotta" /> : <Minus className="h-3.5 w-3.5" />}
                        </button>
                        <span className="w-6 text-center text-sm font-semibold">{item.quantity}</span>
                        <button
                          disabled={busy}
                          onClick={() => handleQty(item.id, item.quantity + 1)}
                          className="flex h-7 w-7 items-center justify-center rounded-full border border-ink/15 hover:bg-parchment"
                        >
                          <Plus className="h-3.5 w-3.5" />
                        </button>
                      </div>
                    </div>
                    <div className="mt-1.5 flex items-center justify-between text-xs">
                      <span className="text-muted">Line total</span>
                      <span className="font-semibold text-ink">₹{item.line_total.toFixed(2)}</span>
                    </div>
                    {item.warnings.length > 0 && (
                      <div className="mt-2 rounded-xl bg-amber-50 px-2.5 py-1.5 text-[11px] text-amber-900">
                        {item.warnings.join(' ')}
                      </div>
                    )}
                  </div>
                ))}
              </div>

              {cart.warnings.length > 0 && (
                <div className="rounded-2xl border border-amber-300/70 bg-amber-50 p-3 text-xs text-amber-950">
                  <div className="mb-1 flex items-center gap-1.5 font-semibold">
                    <AlertTriangle className="h-3.5 w-3.5" />
                    Safety & Allergen Notices
                  </div>
                  <ul className="list-disc pl-4 space-y-0.5">
                    {cart.warnings.map((w, i) => (
                      <li key={i}>{w}</li>
                    ))}
                  </ul>
                </div>
              )}

              <div>
                <label className="mb-1 flex items-center gap-1 text-xs font-semibold text-ink/80">
                  <MapPin className="h-3.5 w-3.5 text-terracotta" />
                  Delivery Address
                </label>
                <input
                  value={address}
                  onChange={(e) => {
                    setAddress(e.target.value);
                    setConfirmation(null);
                  }}
                  placeholder={cart.delivery_address || 'Enter your delivery address'}
                  className="w-full rounded-xl border border-ink/15 bg-white px-3 py-2 text-xs outline-none focus:border-terracotta"
                />
                {cart.using_demo_location && (
                  <p className="mt-1 text-[11px] text-muted">Using disclosed demo city-center coordinates for ETA simulation.</p>
                )}
              </div>

              <div className="rounded-2xl border border-ink/10 bg-white p-3.5 text-xs space-y-1.5">
                <div className="flex justify-between text-muted">
                  <span>Subtotal</span>
                  <span>₹{cart.subtotal.toFixed(2)}</span>
                </div>
                <div className="flex justify-between text-muted">
                  <span>Taxes (5%)</span>
                  <span>₹{cart.tax.toFixed(2)}</span>
                </div>
                <div className="flex justify-between text-muted">
                  <span>Delivery fee {cart.delivery_fee === 0 && '(Free ≥ ₹499)'}</span>
                  <span>₹{cart.delivery_fee.toFixed(2)}</span>
                </div>
                <div className="flex justify-between border-t border-ink/10 pt-2 text-sm font-bold text-ink">
                  <span>Total</span>
                  <span>₹{cart.total.toFixed(2)}</span>
                </div>
              </div>

              {confirmation && (
                <div className="rounded-2xl border-2 border-terracotta/40 bg-parchment/80 p-4 space-y-3">
                  <div className="flex items-center gap-2 text-sm font-semibold text-ink">
                    <ShieldCheck className="h-4.5 w-4.5 text-terracotta" />
                    Explicit Order Confirmation
                  </div>
                  <p className="text-xs text-ink/85">{confirmation.prompt}</p>
                  <div className="text-[11px] text-muted">
                    Snapshot locked to <strong>₹{confirmation.summary.total.toFixed(2)}</strong> ·{' '}
                    {confirmation.summary.dietary_check_passed ? (
                      <span className="inline-flex items-center gap-0.5 text-cardamom font-medium">
                        <CheckCircle2 className="h-3 w-3" /> Diet checks passed
                      </span>
                    ) : (
                      <span className="text-amber-800 font-medium">Review warnings above</span>
                    )}
                  </div>
                  {confirmation.requires_high_value_reconfirm && (
                    <label className="flex items-start gap-2 rounded-xl bg-amber-100/80 p-2.5 text-xs text-amber-950 cursor-pointer">
                      <input
                        type="checkbox"
                        checked={highValueChecked}
                        onChange={(e) => setHighValueChecked(e.target.checked)}
                        className="mt-0.5 accent-terracotta"
                      />
                      <span>
                        I explicitly reconfirm this high-value order total of{' '}
                        <strong>₹{confirmation.summary.total.toFixed(2)}</strong> (over ₹2,000).
                      </span>
                    </label>
                  )}
                  <div className="flex gap-2">
                    <button
                      disabled={busy || (confirmation.requires_high_value_reconfirm && !highValueChecked)}
                      onClick={handlePlaceOrder}
                      className="flex-1 rounded-xl bg-terracotta py-2 text-xs font-semibold text-cream transition hover:bg-terracotta-dark disabled:opacity-50"
                    >
                      Confirm & Place Order
                    </button>
                    <button
                      onClick={() => setConfirmation(null)}
                      className="rounded-xl border border-ink/15 bg-white px-3 py-2 text-xs font-medium text-ink"
                    >
                      Cancel
                    </button>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>

        {user && cart && cart.items.length > 0 && !confirmation && (
          <div className="border-t border-ink/10 bg-cream px-5 py-4">
            <button
              disabled={busy || !cart.can_checkout}
              onClick={handlePrepareCheckout}
              className="w-full rounded-full bg-terracotta py-3 text-sm font-semibold text-cream shadow-sm transition hover:bg-terracotta-dark disabled:opacity-50"
            >
              Review & Confirm Order · ₹{cart.total.toFixed(2)}
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
