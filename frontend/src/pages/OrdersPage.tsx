import { useEffect, useState } from 'react';
import { CheckCircle2, Clock, FastForward, PackageCheck, XCircle } from 'lucide-react';
import { api } from '../lib/api';
import { useApp } from '../context/AppContext';
import type { Order } from '../lib/types';

export function OrdersPage() {
  const { user, setAuthModalOpen, toast } = useApp();
  const [orders, setOrders] = useState<Order[]>([]);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<string | null>(null);

  const loadOrders = () => {
    if (!user) {
      setLoading(false);
      return;
    }
    setLoading(true);
    api
      .orders()
      .then((res) => setOrders(res.orders))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadOrders();
  }, [user]);

  const handleAdvance = async (orderId: string) => {
    setBusyId(orderId);
    try {
      const updated = await api.advanceOrder(orderId);
      setOrders((prev) => prev.map((o) => (o.id === orderId ? updated : o)));
      toast(`Simulated status updated: ${updated.status}`, 'success');
    } catch (err) {
      toast(err instanceof Error ? err.message : 'Failed to advance status', 'error');
    } finally {
      setBusyId(null);
    }
  };

  const handleCancel = async (orderId: string) => {
    setBusyId(orderId);
    try {
      const updated = await api.cancelOrder(orderId);
      setOrders((prev) => prev.map((o) => (o.id === orderId ? updated : o)));
      toast(`Order ${orderId} cancelled.`, 'info');
    } catch (err) {
      toast(err instanceof Error ? err.message : 'Could not cancel order', 'error');
    } finally {
      setBusyId(null);
    }
  };

  if (!user) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-20 text-center">
        <PackageCheck className="mx-auto mb-3 h-10 w-10 text-muted/60" />
        <h1 className="font-display text-2xl font-semibold text-ink">Sign in to view your orders</h1>
        <button
          onClick={() => setAuthModalOpen(true)}
          className="mt-5 rounded-full bg-terracotta px-6 py-2.5 text-sm font-semibold text-cream"
        >
          Sign in / Demo Account
        </button>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-5xl px-4 py-8 sm:px-6 lg:px-8">
      <div className="mb-6 flex flex-wrap items-end justify-between gap-2">
        <div>
          <h1 className="font-display text-3xl font-semibold text-ink sm:text-4xl">Orders & Tracking</h1>
          <p className="mt-1 text-sm text-muted">
            Deterministic simulated delivery lifecycle (Placed → Confirmed → Preparing → Ready for pickup → Out for delivery → Delivered).
          </p>
        </div>
        <span className="rounded-full bg-parchment px-3 py-1 text-xs font-semibold text-muted">
          Simulated Tracking (not a live courier feed)
        </span>
      </div>

      {loading ? (
        <div className="space-y-4">
          {[1, 2].map((n) => (
            <div key={n} className="h-44 animate-pulse rounded-3xl bg-parchment" />
          ))}
        </div>
      ) : orders.length === 0 ? (
        <div className="rounded-3xl border border-ink/10 bg-white p-12 text-center text-muted">
          You haven't placed any orders yet.
        </div>
      ) : (
        <div className="space-y-5">
          {orders.map((order) => {
            const currentIdx = order.lifecycle_steps.indexOf(order.status);
            return (
              <div key={order.id} className="rounded-3xl border border-ink/10 bg-white p-5 shadow-card sm:p-6">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-xs font-bold text-terracotta">{order.id}</span>
                      <span
                        className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${
                          order.status === 'Cancelled'
                            ? 'bg-red-100 text-red-900'
                            : order.status === 'Delivered'
                              ? 'bg-cardamom/15 text-cardamom'
                              : 'bg-terracotta/15 text-terracotta'
                        }`}
                      >
                        {order.status}
                      </span>
                    </div>
                    <h2 className="mt-1 font-display text-xl font-semibold text-ink">
                      {order.restaurant_name} · {order.restaurant_city}
                    </h2>
                    <p className="mt-0.5 text-xs text-muted flex items-center gap-1.5">
                      <Clock className="h-3.5 w-3.5" /> Est. {order.eta_minutes} min · Deliver to: {order.delivery_address}
                    </p>
                  </div>

                  <div className="text-right">
                    <div className="font-display text-xl font-bold text-ink">₹{order.total.toFixed(2)}</div>
                    <div className="mt-2 flex gap-2">
                      {order.can_advance && (
                        <button
                          disabled={busyId === order.id}
                          onClick={() => handleAdvance(order.id)}
                          className="inline-flex items-center gap-1 rounded-full bg-ink px-3 py-1.5 text-xs font-semibold text-cream hover:bg-terracotta disabled:opacity-50"
                        >
                          <FastForward className="h-3 w-3" /> Advance Status
                        </button>
                      )}
                      {order.can_cancel && (
                        <button
                          disabled={busyId === order.id}
                          onClick={() => handleCancel(order.id)}
                          className="inline-flex items-center gap-1 rounded-full border border-red-200 px-3 py-1.5 text-xs font-semibold text-red-800 hover:bg-red-50 disabled:opacity-50"
                        >
                          <XCircle className="h-3 w-3" /> Cancel
                        </button>
                      )}
                    </div>
                  </div>
                </div>

                {/* Progress Timeline */}
                {order.status !== 'Cancelled' && (
                  <div className="mt-5 grid grid-cols-2 gap-2 sm:grid-cols-6">
                    {order.lifecycle_steps.map((step, idx) => {
                      const done = idx <= currentIdx;
                      return (
                        <div
                          key={step}
                          className={`rounded-xl border px-2.5 py-2 text-[11px] font-medium flex items-center gap-1 ${
                            done
                              ? 'border-cardamom/30 bg-cardamom/10 text-cardamom'
                              : 'border-ink/10 bg-cream text-muted'
                          }`}
                        >
                          <CheckCircle2 className={`h-3 w-3 shrink-0 ${done ? 'text-cardamom' : 'text-ink/20'}`} />
                          <span className="truncate">{step}</span>
                        </div>
                      );
                    })}
                  </div>
                )}

                <div className="mt-4 border-t border-ink/5 pt-3 text-xs text-muted flex flex-wrap gap-x-6 gap-y-1">
                  {order.items.map((it, idx) => (
                    <span key={idx}>
                      <strong className="text-ink">{it.quantity}×</strong> {it.dish_name} (₹{it.line_total.toFixed(0)})
                    </span>
                  ))}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
