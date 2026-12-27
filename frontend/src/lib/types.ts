export interface UserProfile {
  diet: 'veg' | 'jain' | 'egg' | 'nonveg' | string;
  allergens: string[];
  city: string;
  default_address: string | null;
  address_lat: number | null;
  address_lng: number | null;
  default_budget: number | null;
  spice_preference: number | null;
}

export interface User {
  id: number;
  email: string;
  full_name: string;
  role: string;
  is_demo: boolean;
  created_at: string;
  profile: UserProfile;
}

export interface DemoAccount {
  email: string;
  label: string;
  summary: string;
  city: string;
  diet: string;
  allergens: string[];
}

export interface Restaurant {
  id: string;
  name: string;
  city: string;
  cuisine: string;
  description: string;
  prompt_injection_detected: boolean;
  injection_flags: string[];
  lat: number;
  lng: number;
  rating: number;
  open_hours: string;
  is_overnight: boolean;
  is_open: boolean;
  availability: 'open' | 'closed';
  price_band: number;
  estimated_delivery_minutes: number;
  distance_km: number;
  image_url: string;
  dish_count?: number;
}

export interface EtaInfo {
  eta_minutes: number;
  prep_minutes: number;
  travel_minutes: number;
  straight_distance_km: number;
  estimated_road_distance_km: number;
  delivery_address: string;
  using_demo_location: boolean;
  estimate_type: string;
  assumptions: string;
}

export interface Dish {
  id: string;
  restaurant_id: string;
  restaurant_name: string;
  restaurant_city: string;
  restaurant_cuisine: string;
  restaurant_is_open: boolean;
  restaurant_rating: number;
  name: string;
  base_name: string;
  variant: string;
  category: string;
  veg_type: 'veg' | 'egg' | 'nonveg';
  jain_friendly: boolean;
  spice_level: number;
  spice_label: string;
  allergens: string[];
  allergens_listed: boolean;
  allergen_status: 'listed' | 'none_listed';
  price: number;
  estimated_complete_total?: number;
  estimated_fee_breakdown?: { subtotal: number; tax: number; delivery_fee: number; total: number };
  prep_minutes: number;
  rating: number;
  image_url: string;
  eta_minutes?: number;
  eta_details?: EtaInfo;
  warnings?: string[];
  eligible?: boolean;
  violations?: string[];
}

export interface CartItem {
  id: number;
  dish_id: string;
  dish_name: string;
  category: string;
  veg_type: string;
  jain_friendly: boolean;
  spice_level: number;
  allergens: string[];
  allergens_listed: boolean;
  allergen_status: string;
  unit_price: number;
  quantity: number;
  line_total: number;
  prep_minutes: number;
  image_url: string;
  warnings: string[];
}

export interface Cart {
  cart_id: number;
  user_id: number;
  restaurant: Restaurant | null;
  items: CartItem[];
  item_count: number;
  subtotal: number;
  tax: number;
  delivery_fee: number;
  total: number;
  requires_high_value_reconfirm: boolean;
  high_value_threshold: number;
  delivery_address: string | null;
  using_demo_location: boolean;
  eta: EtaInfo | null;
  dietary_check_passed: boolean;
  all_allergens_listed: boolean;
  warnings: string[];
  blocking_issues: string[];
  can_checkout: boolean;
  cart_hash: string;
}

export interface ConfirmationPreview {
  confirmation_id: string;
  status: string;
  expires_at: string;
  requires_high_value_reconfirm: boolean;
  high_value_threshold: number;
  prompt: string;
  summary: {
    restaurant: string;
    restaurant_id: string;
    items: CartItem[];
    subtotal: number;
    tax: number;
    delivery_fee: number;
    total: number;
    delivery_address: string;
    using_demo_location: boolean;
    eta: EtaInfo | null;
    dietary_check_passed: boolean;
    warnings: string[];
  };
}

export interface OrderItem {
  dish_id: string;
  dish_name: string;
  veg_type: string;
  jain_friendly: boolean;
  allergens: string[];
  unit_price: number;
  quantity: number;
  line_total: number;
}

export interface OrderEvent {
  status: string;
  note: string;
  simulated: boolean;
  created_at: string;
}

export interface Order {
  id: string;
  user_id: number;
  restaurant_id: string;
  restaurant_name: string;
  restaurant_city: string;
  status: string;
  subtotal: number;
  tax: number;
  delivery_fee: number;
  total: number;
  delivery_address: string;
  eta_minutes: number;
  eta_breakdown: EtaInfo;
  dietary_warnings: string[];
  is_simulated_tracking: boolean;
  can_cancel: boolean;
  can_advance: boolean;
  lifecycle_steps: string[];
  items: OrderItem[];
  events: OrderEvent[];
  created_at: string;
  updated_at: string;
}

export interface ToolTraceEntry {
  tool: string;
  arguments: Record<string, unknown>;
  ok: boolean;
  summary: string;
}

export interface AgentResponse {
  session_id: string;
  reply: string;
  tool_trace: ToolTraceEntry[];
  recommendations: Dish[];
  confirmation: ConfirmationPreview | null;
  order: Order | null;
  cart: Cart | null;
  flags: {
    asked_clarification: boolean;
    refused_or_alternative: boolean;
    ignored_injection: boolean;
    requires_high_value_reconfirm: boolean;
    order_placed: boolean;
    confirm_before_order: boolean;
  };
  constraints: Record<string, unknown>;
}

export interface CatalogMeta {
  cities: string[];
  cuisines: string[];
  categories: string[];
  allergens: string[];
  counts: { restaurants: number; open_restaurants: number; dishes: number };
}
