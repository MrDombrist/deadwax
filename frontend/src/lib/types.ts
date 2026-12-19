// Shapes of the API answers, mirror of backend/app/schemas

export type User = { id: string; email: string; display_name: string; role: "customer" | "admin"; created_at: string };
export type SessionOut = { access_token: string; token_type: "bearer"; expires_in: number; user: User };

export type Grade = "M" | "NM" | "VG+" | "VG" | "G+" | "G";
export type Kind = "record" | "turntable" | "guitar" | "furniture" | "accessory";

export type ProductCard = {
  id: string;
  slug: string;
  kind: Kind;
  title: string;
  subtitle: string | null;
  price_cents: number;
  image_url: string | null;
  in_stock: boolean;
  artist: string | null;
  year: number | null;
  grade: Grade | null;
};

export type ProductDetail = ProductCard & {
  sku: string;
  description: string | null;
  stock: number;
  specs: Record<string, unknown>;
  genres: { slug: string; name: string }[];
  record: {
    artist: { slug: string; name: string };
    label: string | null;
    year: number | null;
    format: string;
    rpm: number;
    weight_g: number | null;
    media_grade: Grade;
    sleeve_grade: Grade;
    tracks: { position: string; title: string; duration_s: number | null }[];
  } | null;
  rating: number | null;
  reviews: number;
};

export type Page<T> = { items: T[]; total: number; page: number; size: number };
export type SearchHit = ProductCard & { score: number };
export type Suggestion = { type: "product" | "artist"; slug: string; label: string };

export type Review = { id: string; rating: number; body: string; author: string; verified: boolean; created_at: string };

export type CartLine = { product: ProductCard; quantity: number; line_cents: number; available: boolean };
export type Cart = { items: CartLine[]; count: number; subtotal_cents: number };

export type OrderStatus = "pending" | "paid" | "in_production" | "shipped" | "delivered" | "cancelled";
export type OrderCard = { id: string; number: string; status: OrderStatus; total_cents: number; created_at: string };
export type Order = OrderCard & {
  shipping: Record<string, string | null>;
  note: string | null;
  items: { title: string; unit_price_cents: number; quantity: number; product_id: string | null; build_code: string | null }[];
};

export type Build = {
  share_code: string;
  model: string;
  model_name: string;
  title: string | null;
  selections: Record<string, string>;
  price_cents: number;
  lead_days: number;
  current_price_cents: number;
  still_buildable: boolean;
  created_at: string;
};
