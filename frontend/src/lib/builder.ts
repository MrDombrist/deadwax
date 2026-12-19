// Custom Shop logic: option rules, price and lead time.
// The catalog is the same JSON the backend seeds into build_models / options / option_rules,
// so the page and the server never disagree on what can be built. The server recounts
// the price on save and at checkout, numbers here are only a preview
import catalog from "../../../backend/app/seed/configurator.json";

export type Viewer = {
  model?: string;
  grain?: boolean;
  roughness?: number;
  color?: string | null;
  metal?: string | null;
  pickups?: "hh" | "p90" | "sss";
};

export type Option = {
  code: string;
  name: string;
  description?: string;
  price_delta_cents: number;
  lead_delta_days: number;
  is_default?: boolean;
  viewer: Viewer;
};

export type Group = { code: string; name: string; options: Option[] };

export type Rule = {
  kind: "requires" | "excludes";
  group_code: string;
  option_code: string;
  target_group_code: string;
  target_option_code: string;
  message: string;
};

export type BuildModel = {
  code: string;
  kind: string;
  name: string;
  description: string;
  base_price_cents: number;
  base_lead_days: number;
  groups: Group[];
  rules: Rule[];
};

export type Selections = Record<string, string>;

export const MODELS = catalog.models as BuildModel[];

export function getModel(code: string | undefined) {
  return MODELS.find((m) => m.code === code) ?? MODELS[0];
}

export function defaults(model: BuildModel): Selections {
  return Object.fromEntries(
    model.groups.map((g) => [g.code, (g.options.find((o) => o.is_default) ?? g.options[0]).code]),
  );
}

/** why this option can not be picked right now, or null if it can */
export function blockedBy(model: BuildModel, sel: Selections, group: string, option: string): Rule | null {
  for (const r of model.rules) {
    if (sel[r.group_code] !== r.option_code || r.target_group_code !== group) continue;
    if (r.kind === "requires" && option !== r.target_option_code) return r;
    if (r.kind === "excludes" && option === r.target_option_code) return r;
  }
  return null;
}

/**
 * Apply one choice and repair everything it breaks. Returns the new selections and
 * human notes about what was switched automatically, so the user is never surprised
 */
export function choose(model: BuildModel, sel: Selections, group: string, option: string) {
  const next = { ...sel, [group]: option };
  const notes: string[] = [];
  for (let pass = 0; pass < 5; pass++) {
    let changed = false;
    for (const g of model.groups) {
      if (g.code === group || !blockedBy(model, next, g.code, next[g.code])) continue;
      const fallback = g.options.find((o) => !blockedBy(model, next, g.code, o.code));
      if (!fallback) continue;
      const rule = blockedBy(model, next, g.code, next[g.code])!;
      next[g.code] = fallback.code;
      notes.push(`${g.name} → ${fallback.name}. ${rule.message}`);
      changed = true;
    }
    if (!changed) break;
  }
  return { sel: next, notes };
}

export function pick(model: BuildModel, sel: Selections) {
  return model.groups.map((g) => ({ group: g, option: g.options.find((o) => o.code === sel[g.code]) ?? g.options[0] }));
}

export function quote(model: BuildModel, sel: Selections) {
  const parts = pick(model, sel);
  const cents = parts.reduce((s, p) => s + p.option.price_delta_cents, model.base_price_cents);
  const days = parts.reduce((s, p) => s + p.option.lead_delta_days, model.base_lead_days);
  return { cents, days };
}

/** everything the 3d view needs, merged from all selected options */
export function viewerState(model: BuildModel, sel: Selections): Viewer {
  return pick(model, sel).reduce<Viewer>((v, p) => ({ ...v, ...p.option.viewer }), {});
}

export const euro = (cents: number) =>
  "€" + Math.round(cents / 100).toLocaleString("en-US").replace(/,/g, " ");

/** selections live in the url, so a build can be sent as a plain link */
export function readUrl(model: BuildModel): Selections {
  const base = defaults(model);
  const q = new URLSearchParams(window.location.search);
  let sel = base;
  for (const g of model.groups) {
    const v = q.get(g.code);
    if (v && g.options.some((o) => o.code === v) && !blockedBy(model, sel, g.code, v)) {
      sel = choose(model, sel, g.code, v).sel;
    }
  }
  return sel;
}

export function writeUrl(sel: Selections) {
  const q = new URLSearchParams(sel);
  window.history.replaceState(null, "", `${window.location.pathname}?${q}`);
}
