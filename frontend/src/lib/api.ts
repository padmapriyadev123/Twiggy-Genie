import type {
  AgentResponse,
  Cart,
  CatalogMeta,
  ConfirmationPreview,
  DemoAccount,
  Dish,
  Order,
  Restaurant,
  User,
} from './types';

const API_BASE = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '');
const TOKEN_KEY = 'twiggy_genie_token';

export function getStoredToken(): string | null {
  try {
    return localStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

export function setStoredToken(token: string | null): void {
  try {
    if (token) localStorage.setItem(TOKEN_KEY, token);
    else localStorage.removeItem(TOKEN_KEY);
  } catch {
    // ignore storage errors
  }
}

export class ApiError extends Error {
  status: number;
  code?: string;
  constructor(message: string, status: number, code?: string) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getStoredToken();
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...((options.headers as Record<string, string>) || {}),
  };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }
  const resp = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (!resp.ok) {
    let msg = `Request failed (${resp.status})`;
    let code: string | undefined;
    try {
      const err = await resp.json();
      if (typeof err.detail === 'string') msg = err.detail;
      else if (err.detail && typeof err.detail === 'object') {
        msg = err.detail.message || msg;
        code = err.detail.code;
      }
    } catch {
      // ignore json parse failure
    }
    throw new ApiError(msg, resp.status, code);
  }
  return resp.json();
}

export const api = {
  health: () => request<{ status: string; restaurants_seeded: number; gemini_configured: boolean; mcp_tool_count: number }>('/health'),
  meta: () => request<CatalogMeta>('/api/meta'),
  demoAccounts: () => request<{ enabled?: boolean; accounts: DemoAccount[]; note: string }>('/api/auth/demo-accounts'),
  demoLogin: (email: string) =>
    request<{ access_token: string; user: User }>('/api/auth/demo-login', {
      method: 'POST',
      body: JSON.stringify({ email }),
    }),
  register: (payload: {
    email: string;
    password: string;
    full_name: string;
    city: string;
    diet: string;
    allergens: string[];
  }) => request<{ access_token: string; user: User }>('/api/auth/register', { method: 'POST', body: JSON.stringify(payload) }),
  login: (email: string, password: string) =>
    request<{ access_token: string; user: User }>('/api/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) }),
  me: () => request<User>('/api/auth/me'),
  updateProfile: (payload: Partial<User['profile']>) =>
    request<User>('/api/auth/profile', { method: 'PATCH', body: JSON.stringify(payload) }),

  restaurants: (params: Record<string, string | number | boolean | undefined>) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== '' && v !== null) qs.set(k, String(v));
    });
    return request<{ total: number; items: Restaurant[] }>(`/api/restaurants?${qs.toString()}`);
  },
  restaurant: (id: string) => request<Restaurant>(`/api/restaurants/${id}`),
  menu: (id: string, params: Record<string, string | number | boolean | undefined> = {}) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== '' && v !== null) qs.set(k, String(v));
    });
    return request<{ restaurant: Restaurant; total_dishes: number; dishes: Dish[] }>(`/api/restaurants/${id}/menu?${qs.toString()}`);
  },
  dishes: (params: Record<string, string | number | boolean | undefined>) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== '' && v !== null) qs.set(k, String(v));
    });
    return request<{ total: number; items: Dish[] }>(`/api/dishes?${qs.toString()}`);
  },

  getCart: () => request<Cart>('/api/cart'),
  addToCart: (dish_id: string, quantity = 1, replace_existing_restaurant = false) =>
    request<Cart>('/api/cart/items', {
      method: 'POST',
      body: JSON.stringify({ dish_id, quantity, replace_existing_restaurant }),
    }),
  updateCartItem: (itemId: number | string, quantity: number) =>
    request<Cart>(`/api/cart/items/${itemId}`, { method: 'PATCH', body: JSON.stringify({ quantity }) }),
  removeCartItem: (itemId: number | string) =>
    request<Cart>(`/api/cart/items/${itemId}`, { method: 'DELETE' }),
  clearCart: () => request<Cart>('/api/cart', { method: 'DELETE' }),
  updateCartAddress: (delivery_address: string) =>
    request<Cart>('/api/cart/address', { method: 'PUT', body: JSON.stringify({ delivery_address }) }),
  prepareCheckout: (delivery_address?: string) =>
    request<ConfirmationPreview>('/api/cart/prepare-checkout', {
      method: 'POST',
      body: JSON.stringify({ delivery_address }),
    }),
  placeOrder: (payload: { confirmation_id: string; confirmed: boolean; reconfirm_high_value?: boolean }) =>
    request<Order>('/api/orders', { method: 'POST', body: JSON.stringify(payload) }),

  orders: () => request<{ orders: Order[]; total: number; is_simulated_tracking: boolean }>('/api/orders'),
  order: (id: string) => request<Order>(`/api/orders/${id}`),
  advanceOrder: (id: string) => request<Order>(`/api/orders/${id}/advance`, { method: 'POST' }),
  cancelOrder: (id: string) => request<Order>(`/api/orders/${id}/cancel`, { method: 'POST' }),

  agentSessions: () => request<{ sessions: { id: string; title: string; updated_at: string }[] }>('/api/agent/sessions'),
  agentSession: (id: string) =>
    request<{ id: string; title: string; messages: { id: number; role: 'user' | 'assistant'; content: string; metadata?: Partial<AgentResponse> }[] }>(
      `/api/agent/sessions/${id}`
    ),
};

export interface StreamEventHandlers {
  onSession?: (data: { session_id: string; model: string }) => void;
  onStage?: (data: { stage: string; label: string }) => void;
  onToolCall?: (data: { tool: string; arguments: Record<string, unknown> }) => void;
  onToolResult?: (data: { tool: string; arguments: Record<string, unknown>; ok: boolean; summary: string }) => void;
  onRecommendations?: (items: Dish[]) => void;
  onConfirmation?: (confirmation: ConfirmationPreview) => void;
  onOrder?: (order: Order) => void;
  onFinal?: (data: AgentResponse) => void;
  onError?: (message: string) => void;
}

export async function streamGenieChat(
  payload: { message: string; session_id?: string | null; city?: string; delivery_address?: string },
  handlers: StreamEventHandlers
): Promise<void> {
  const token = getStoredToken();
  const resp = await fetch(`${API_BASE}/api/agent/chat`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: JSON.stringify(payload),
  });
  if (!resp.ok || !resp.body) {
    let msg = `Chat stream failed (${resp.status})`;
    try {
      const e = await resp.json();
      msg = e.detail || msg;
    } catch {
      // ignore
    }
    handlers.onError?.(msg);
    return;
  }

  const reader = resp.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const chunks = buffer.split('\n\n');
    buffer = chunks.pop() || '';
    for (const chunk of chunks) {
      const lines = chunk.split('\n');
      let eventName = 'message';
      let dataStr = '';
      for (const line of lines) {
        if (line.startsWith('event:')) eventName = line.slice(6).trim();
        else if (line.startsWith('data:')) dataStr += line.slice(5).trim();
      }
      if (!dataStr) continue;
      try {
        const parsed = JSON.parse(dataStr);
        if (eventName === 'session') handlers.onSession?.(parsed);
        else if (eventName === 'stage') handlers.onStage?.(parsed);
        else if (eventName === 'tool_call') handlers.onToolCall?.(parsed);
        else if (eventName === 'tool_result') handlers.onToolResult?.(parsed);
        else if (eventName === 'recommendations') handlers.onRecommendations?.(parsed.items || []);
        else if (eventName === 'confirmation') handlers.onConfirmation?.(parsed.confirmation);
        else if (eventName === 'order') handlers.onOrder?.(parsed.order);
        else if (eventName === 'final') handlers.onFinal?.(parsed);
        else if (eventName === 'error') handlers.onError?.(parsed.message || 'Unknown error');
      } catch {
        // ignore malformed frame
      }
    }
  }
}
