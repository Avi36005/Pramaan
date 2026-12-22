import type { Bundle } from "./types";

export type Rates = { pages: number; accepted: number; wrong: number; review: number; abstain: number };

/** Both headline sets added together for one method: B0 is plain Patram, V3 is Pramaan v4. */
export function headline(b: Bundle, key: "B0" | "V3"): Rates {
  const sum: Rates = { pages: 0, accepted: 0, wrong: 0, review: 0, abstain: 0 };
  for (const r of b.runs) if (r.kind === "headline") {
    const v = r.variants[key];
    sum.pages += r.N; sum.accepted += v.accepted; sum.wrong += v.wrong_accepted; sum.review += v.review; sum.abstain += v.abstain;
  }
  return sum;
}

export type Inputs = { volume: number; manualMinutes: number; hourlyCost: number; reviewMinutes: number; readCost: number; errorCost: number };
export type Method = { rates: Rates; readsPerPage: number };
export type Month = { checked: number; hours: number; wrong: number; staff: number; model: number; errors: number; total: number };
export const LIMIT = 1e9;

/** One field as typed. Null for blank, negative, unclear or above the limit, so a gap is never read as zero. */
export function parseInput(text: string): number | null {
  let s = text.trim().replace(/^(₹|rs\.?)\s*/i, "");
  if (/^\d{1,3}(,\d{2,3})*,\d{3}(\.\d+)?$/.test(s)) s = s.replaceAll(",", "");
  if (!/^(\d+(\.\d*)?|\.\d+)$/.test(s)) return null;
  const n = Number(s);
  return n <= LIMIT ? n : null;
}

/** Projected month. Every page a method does not accept goes to a person. Checking by hand is assumed to make no mistakes. */
export function project(i: Inputs, m?: Method): Month {
  const share = (n: number) => m && m.rates.pages ? i.volume * n / m.rates.pages : 0;
  const checked = m ? share(m.rates.review + m.rates.abstain) : i.volume;
  const hours = checked * (m ? i.reviewMinutes : i.manualMinutes) / 60;
  const wrong = m ? share(m.rates.wrong) : 0;
  const staff = hours * i.hourlyCost, model = m ? i.volume * m.readsPerPage * i.readCost : 0, errors = wrong * i.errorCost;
  return { checked, hours, wrong, staff, model, errors, total: staff + model + errors };
}
