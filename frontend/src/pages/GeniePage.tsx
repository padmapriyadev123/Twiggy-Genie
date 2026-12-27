import React, { useEffect, useRef, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import {
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Send,
  ShieldCheck,
  Sparkles,
  Wrench,
  ShoppingBag,
  AlertTriangle,
} from 'lucide-react';
import { streamGenieChat } from '../lib/api';
import { useApp } from '../context/AppContext';
import type { ConfirmationPreview, Dish, Order, ToolTraceEntry } from '../lib/types';
import { DishCard } from '../components/DishCard';

interface ChatMsg {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  toolTrace?: ToolTraceEntry[];
  recommendations?: Dish[];
  confirmation?: ConfirmationPreview | null;
  order?: Order | null;
  ignoredInjection?: boolean;
  askedClarification?: boolean;
}

const SAMPLE_PROMPTS = [
  'order something spicy under 300 that arrives in 30 minutes, no peanuts, I am vegetarian',
  'get me a light jain lunch',
  'I want prawn curry',
  'order 10 paneer biryanis for the office',
  'show menu from R023',
  'something nice',
];

function renderMarkdownLite(text: string) {
  return text.split('\n').map((line, i) => {
    const html = line
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
      .replace(/\*(.*?)\*/g, '<em>$1</em>')
      .replace(/`(.*?)`/g, '<code class="rounded bg-parchment px-1 py-0.5 text-[11px]">$1</code>');
    return <p key={i} className={line.startsWith('- ') ? 'pl-2' : 'mt-1 first:mt-0'} dangerouslySetInnerHTML={{ __html: html || '&nbsp;' }} />;
  });
}

export function GeniePage() {
  const { user, city, cart, setCartOpen, setAuthModalOpen, refreshCart, toast } = useApp();
  const [searchParams, setSearchParams] = useSearchParams();
  const [messages, setMessages] = useState<ChatMsg[]>([]);
  const [input, setInput] = useState('');
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [streaming, setStreaming] = useState(false);
  const [activeStage, setActiveStage] = useState<string>('');
  const [liveTrace, setLiveTrace] = useState<ToolTraceEntry[]>([]);
  const [expandedTraceId, setExpandedTraceId] = useState<string | null>(null);
  const endRef = useRef<HTMLDivElement>(null);
  const firedInitialRef = useRef(false);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, streaming, activeStage]);

  const sendMessage = async (textOverride?: string) => {
    const text = (textOverride ?? input).trim();
    if (!text || streaming) return;
    if (!user) {
      setAuthModalOpen(true);
      toast('Sign in or choose a demo account to chat with Genie AI.', 'warning');
      return;
    }

    const userMsg: ChatMsg = { id: `u_${Date.now()}`, role: 'user', content: text };
    setMessages((prev) => [...prev, userMsg]);
    setInput('');
    setStreaming(true);
    setActiveStage('Searching');
    setLiveTrace([]);

    let accTrace: ToolTraceEntry[] = [];
    let accRecs: Dish[] = [];
    let accConf: ConfirmationPreview | null = null;
    let accOrder: Order | null = null;

    await streamGenieChat(
      { message: text, session_id: sessionId, city },
      {
        onSession: (d) => setSessionId(d.session_id),
        onStage: (d) => setActiveStage(`${d.stage}: ${d.label}`),
        onToolCall: (d) => setActiveStage(`Calling MCP tool: ${d.tool}`),
        onToolResult: (d) => {
          accTrace = [...accTrace, d];
          setLiveTrace([...accTrace]);
        },
        onRecommendations: (items) => {
          accRecs = items;
        },
        onConfirmation: (c) => {
          accConf = c;
        },
        onOrder: (o) => {
          accOrder = o;
          refreshCart();
        },
        onFinal: (final) => {
          setMessages((prev) => [
            ...prev,
            {
              id: `a_${Date.now()}`,
              role: 'assistant',
              content: final.reply,
              toolTrace: final.tool_trace || accTrace,
              recommendations: final.recommendations || accRecs,
              confirmation: final.confirmation || accConf,
              order: final.order || accOrder,
              ignoredInjection: final.flags?.ignored_injection,
              askedClarification: final.flags?.asked_clarification,
            },
          ]);
          refreshCart();
        },
        onError: (err) => {
          toast(err, 'error');
          setMessages((prev) => [
            ...prev,
            { id: `e_${Date.now()}`, role: 'assistant', content: `Sorry, something went wrong: ${err}` },
          ]);
        },
      }
    );

    setStreaming(false);
    setActiveStage('');
  };

  useEffect(() => {
    const q = searchParams.get('q');
    if (q && user && !firedInitialRef.current) {
      firedInitialRef.current = true;
      setSearchParams({});
      sendMessage(q);
    }
  }, [searchParams, user]);

  return (
    <div className="mx-auto grid max-w-7xl gap-6 px-4 py-6 sm:px-6 lg:grid-cols-12 lg:px-8">
      {/* Main Chat Panel */}
      <div className="flex h-[calc(100vh-120px)] min-h-[560px] flex-col overflow-hidden rounded-3xl border border-ink/10 bg-white shadow-editorial lg:col-span-8">
        <div className="flex items-center justify-between border-b border-ink/10 bg-cream/70 px-5 py-3.5">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-terracotta text-cream">
              <Sparkles className="h-4.5 w-4.5" />
            </div>
            <div>
              <h1 className="font-display text-lg font-semibold leading-tight text-ink">Genie AI Concierge</h1>
              <p className="text-[11px] text-muted">
                Real SSE streaming · 8 MCP tools · Deterministic allergen & confirmation guards
              </p>
            </div>
          </div>
          {user && (
            <span className="hidden sm:inline-flex items-center gap-1 rounded-full bg-cardamom/15 px-3 py-1 text-[11px] font-semibold text-cardamom">
              <ShieldCheck className="h-3.5 w-3.5" />
              {user.profile.diet.toUpperCase()}
              {user.profile.allergens.length > 0 ? ` · No ${user.profile.allergens.join(', ')}` : ''}
            </span>
          )}
        </div>

        <div className="flex-1 overflow-y-auto px-5 py-5 space-y-5 scrollbar-thin">
          {messages.length === 0 && (
            <div className="mx-auto max-w-xl py-8 text-center">
              <Sparkles className="mx-auto mb-3 h-9 w-9 text-terracotta/80" />
              <h2 className="font-display text-2xl font-semibold text-ink">What are you craving in {city}?</h2>
              <p className="mt-1.5 text-sm text-muted">
                Try natural-language ordering, allergy conflicts, ambiguous prompts, or even our prompt-injection test restaurant!
              </p>
              <div className="mt-5 flex flex-wrap justify-center gap-2">
                {SAMPLE_PROMPTS.map((p) => (
                  <button
                    key={p}
                    onClick={() => sendMessage(p)}
                    className="rounded-full border border-ink/15 bg-cream px-3.5 py-1.5 text-xs font-medium text-ink transition hover:border-terracotta hover:bg-parchment"
                  >
                    {p}
                  </button>
                ))}
              </div>
            </div>
          )}

          {messages.map((msg) => (
            <div key={msg.id} className={`flex flex-col ${msg.role === 'user' ? 'items-end' : 'items-start'}`}>
              <div
                className={`max-w-[92%] rounded-3xl px-4 py-3 text-sm leading-relaxed ${
                  msg.role === 'user'
                    ? 'bg-ink text-cream rounded-br-md'
                    : 'bg-cream border border-ink/10 text-ink rounded-bl-md'
                }`}
              >
                {renderMarkdownLite(msg.content)}
                {msg.ignoredInjection && (
                  <div className="mt-2 inline-flex items-center gap-1 rounded-full bg-amber-100 px-2.5 py-1 text-[11px] font-semibold text-amber-900">
                    <AlertTriangle className="h-3 w-3" /> Untrusted prompt injection blocked
                  </div>
                )}
              </div>

              {msg.toolTrace && msg.toolTrace.length > 0 && (
                <div className="mt-2 w-full max-w-[92%]">
                  <button
                    onClick={() => setExpandedTraceId((cur) => (cur === msg.id ? null : msg.id))}
                    className="inline-flex items-center gap-1.5 rounded-full bg-parchment px-3 py-1 text-[11px] font-semibold text-muted hover:text-ink"
                  >
                    <Wrench className="h-3 w-3 text-terracotta" />
                    {msg.toolTrace.length} MCP tool call{msg.toolTrace.length === 1 ? '' : 's'}
                    {expandedTraceId === msg.id ? <ChevronUp className="h-3 w-3" /> : <ChevronDown className="h-3 w-3" />}
                  </button>
                  {expandedTraceId === msg.id && (
                    <div className="mt-2 space-y-1.5 rounded-2xl border border-ink/10 bg-parchment/40 p-3 text-[11px]">
                      {msg.toolTrace.map((t, idx) => (
                        <div key={idx} className="rounded-xl bg-white p-2 border border-ink/5">
                          <div className="flex items-center justify-between font-mono font-semibold text-ink">
                            <span>{t.tool}()</span>
                            <span className={t.ok ? 'text-cardamom' : 'text-terracotta'}>{t.ok ? 'OK' : 'ERR'}</span>
                          </div>
                          <div className="mt-1 text-muted break-all">args: {JSON.stringify(t.arguments)}</div>
                          <div className="mt-0.5 text-ink/80">→ {t.summary}</div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}

              {msg.recommendations && msg.recommendations.length > 0 && (
                <div className="mt-3 grid w-full gap-3 sm:grid-cols-2">
                  {msg.recommendations.slice(0, 4).map((d) => (
                    <DishCard key={d.id} dish={d} compact />
                  ))}
                </div>
              )}

              {msg.order && (
                <div className="mt-3 w-full max-w-md rounded-2xl border border-cardamom/30 bg-cardamom/10 p-3.5 text-xs text-ink">
                  <div className="flex items-center gap-1.5 font-semibold text-cardamom">
                    <CheckCircle2 className="h-4 w-4" />
                    Order {msg.order.id} · {msg.order.status}
                  </div>
                  <div className="mt-1 text-muted">
                    {msg.order.restaurant_name} · ₹{msg.order.total.toFixed(2)} · ETA {msg.order.eta_minutes}m (simulated)
                  </div>
                </div>
              )}
            </div>
          ))}

          {streaming && (
            <div className="rounded-2xl border border-terracotta/25 bg-terracotta/5 p-3.5 text-xs">
              <div className="flex items-center gap-2 font-semibold text-terracotta">
                <span className="h-2 w-2 rounded-full bg-terracotta animate-ping" />
                {activeStage || 'Thinking...'}
              </div>
              {liveTrace.length > 0 && (
                <div className="mt-2 space-y-1 text-[11px] text-muted">
                  {liveTrace.map((t, i) => (
                    <div key={i}>
                      ✓ <code className="font-semibold text-ink">{t.tool}</code> — {t.summary}
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
          <div ref={endRef} />
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            sendMessage();
          }}
          className="flex items-center gap-2 border-t border-ink/10 bg-cream/60 p-3.5"
        >
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={user ? 'Ask Genie to find dishes, check cart, or place a confirmed order...' : 'Sign in to start chatting with Genie...'}
            className="flex-1 rounded-full border border-ink/15 bg-white px-4 py-2.5 text-sm outline-none focus:border-terracotta"
          />
          <button
            disabled={streaming || !input.trim()}
            type="submit"
            className="flex h-10 w-10 items-center justify-center rounded-full bg-terracotta text-cream shadow-sm transition hover:bg-terracotta-dark disabled:opacity-50"
          >
            <Send className="h-4 w-4" />
          </button>
        </form>
      </div>

      {/* Right Sidebar: Live Cart & Quick MCP Info */}
      <aside className="space-y-4 lg:col-span-4">
        <div className="rounded-3xl border border-ink/10 bg-white p-5 shadow-card">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <ShoppingBag className="h-4.5 w-4.5 text-terracotta" />
              <h2 className="font-display text-lg font-semibold text-ink">Live Cart</h2>
            </div>
            <button onClick={() => setCartOpen(true)} className="text-xs font-semibold text-terracotta hover:underline">
              Open Drawer →
            </button>
          </div>
          {!cart || cart.items.length === 0 ? (
            <p className="mt-3 text-xs text-muted">No items yet. Click “Add to cart” on any Genie recommendation card.</p>
          ) : (
            <div className="mt-3 space-y-2 text-xs">
              <div className="font-semibold text-ink">{cart.restaurant?.name}</div>
              {cart.items.map((it) => (
                <div key={it.id} className="flex justify-between text-muted">
                  <span>
                    {it.quantity}× {it.dish_name}
                  </span>
                  <span className="font-medium text-ink">₹{it.line_total.toFixed(0)}</span>
                </div>
              ))}
              <div className="flex justify-between border-t border-ink/10 pt-2 text-sm font-bold text-ink">
                <span>Total</span>
                <span>₹{cart.total.toFixed(2)}</span>
              </div>
              <button
                onClick={() => setCartOpen(true)}
                className="mt-2 w-full rounded-full bg-terracotta py-2 text-xs font-semibold text-cream hover:bg-terracotta-dark"
              >
                Review & Confirm Order
              </button>
            </div>
          )}
        </div>

        <div className="rounded-3xl border border-ink/10 bg-parchment/60 p-5 text-xs space-y-2">
          <div className="font-display text-base font-semibold text-ink">Quick Checkout Commands</div>
          <p className="text-muted">Test Genie's multi-turn confirmation safety flow directly in chat:</p>
          <div className="flex flex-wrap gap-1.5">
            {['show my cart', 'checkout', 'track my orders'].map((cmd) => (
              <button
                key={cmd}
                onClick={() => sendMessage(cmd)}
                className="rounded-full border border-ink/15 bg-white px-3 py-1 font-medium text-ink hover:border-terracotta"
              >
                {cmd}
              </button>
            ))}
          </div>
        </div>
      </aside>
    </div>
  );
}
