const SYMBOL: Record<string, string> = { INR: "₹", EUR: "€", GBP: "£", USD: "US$", AUD: "A$", CAD: "CA$", SGD: "S$", AED: "AED " };

/** Integer minor units -> display string. Indian grouping for INR, western grouping otherwise. */
export function money(minor: number | null | undefined, unit?: string | null): string {
  if (minor === null || minor === undefined) return "—";
  const neg = minor < 0;
  const m = Math.abs(minor);
  const r = Math.floor(m / 100).toString();
  const p = (m % 100).toString().padStart(2, "0");
  const grouped = unit === "INR"
    ? (r.length > 3 ? r.slice(0, -3).replace(/\B(?=(\d{2})+(?!\d))/g, ",") + "," + r.slice(-3) : r)
    : r.replace(/\B(?=(\d{3})+(?!\d))/g, ",");
  const sym = unit ? SYMBOL[unit] ?? `${unit} ` : "";
  return `${neg ? "−" : ""}${sym}${grouped}.${p}`;
}

/** What a person types, as printed: 1,63,488.64 or Rs. 163,488.64 -> 163488.64. Null if it is not a clear amount. */
export function typedAmount(text: string): string | null {
  let s = text.trim().replace("−", "-").replace(/^(-?)\s*(rs\.?|inr|₹|[a-z]{0,2}\$|€|£)\s*/i, "$1");
  if (/^-?\d{1,3}(,\d{2,3})*,\d{3}(\.\d{1,2})?$/.test(s)) s = s.replaceAll(",", "");
  return /^-?\d{1,12}(\.\d{1,2})?$/.test(s) ? s : null;
}

export const pct = (x: number | null | undefined, d = 1) => (x === null || x === undefined ? "n/a" : `${(x * 100).toFixed(d)}%`);

export const STAGES: Record<string, { name: string; what: string }> = {
  B0: { name: "Plain Patram", what: "One direct question: what is payable now?" },
  B1: { name: "Structured read", what: "Patram lists the summary rows with roles; its payable row is trusted." },
  V1: { name: "+ Arithmetic check", what: "Deterministic verifier checks total and payable equations in integer paise." },
  V2: { name: "+ Audit and summary reads", what: "Unchecked answers get a whole-page audit read and (v4) a summary-block recompute." },
  V3: { name: "+ Frozen risk policy", what: "Threshold fitted on calibration sets only, frozen before any test label was opened." },
};

export const STATUS_LABEL = { accept: "Accepted", review: "Send for review", abstain: "Abstain" } as const;

export const OUTCOME_LABEL: Record<string, string> = {
  correct_accept: "Accepted, correct", wrong_accept: "Accepted, wrong", review: "Sent for review", abstain: "Abstained",
};

export const PROMPT_LABEL: Record<string, string> = {
  B0: "Direct question", B1: "Structured summary rows", A1: "Whole-page audit", A2: "Summary-block recompute (v4)", R1: "Cropped re-read",
};

export const REASON: Record<string, string> = {
  EXPLICIT_BALANCE: "The page prints a payable amount.",
  DIRECT_ANSWER: "Taken as the model answered it, with no checks.",
  MATH_MATCH: "At least one checkable equation passed.",
  MATH_MISMATCH: "The invoice total or payable equation failed.",
  MATH_UNCHECKED: "The first structured read listed too few rows to check the arithmetic.",
  AUDIT_CONFIRMED: "A whole-page audit read found the same payable.",
  AUDIT_CONFLICT: "The audit read found a different payable.",
  AUDIT_UNRESOLVED: "The audit read gave no usable value.",
  AUDIT_BLANK_TARGET: "The audit read saw a blank payable row.",
  SUMMARY_MATH_CONFIRMED: "The summary-block recompute reproduced the same payable.",
  SUMMARY_MATH_CONFLICT: "The summary-block recompute disagrees with the first read.",
  SUMMARY_UNCHECKED: "The summary block could not be recomputed.",
  FIELD_MISSING: "No payable amount is printed. Nothing is calculated in its place.",
  DUPLICATE_CONFLICTING_TARGET: "Two different payable amounts are printed.",
  MODEL_UNKNOWN: "The model reported that no answer is printed.",
  MODEL_CONFLICT: "The model reported contradictory amounts.",
  REREAD_UNRESOLVED: "A cropped re-read could not settle the disagreement.",
  ADJUSTMENT_UNRECONCILED: "Payments or balances could not be tied to the printed amount.",
  ADJUSTMENT_WITHOUT_BALANCE: "Adjustments are shown but no final amount is readable.",
  TOTAL_AS_PAYABLE_NO_ADJUSTMENT: "No adjustments appear, so the invoice total is the amount due.",
  AMOUNT_AMBIGUOUS_SEPARATOR: "The number's separators are ambiguous.",
  AMOUNT_UNPARSEABLE: "The amount text could not be parsed.",
  RISK_ABOVE_THRESHOLD: "Risk score is above the frozen policy threshold.",
  EXPLICIT_TOTAL: "The page prints an invoice total.",
  FIELD_UNREADABLE: "The model reported that the amount cannot be read.",
  STATE_CONFLICT: "The model reported that the page contradicts itself.",
  MIXED_CURRENCY: "The payable amount appears in more than one currency.",
  REREAD_CONFIRMED: "A cropped re-read confirmed the amount.",
  AUDIT_NO_VALUE: "There was no first amount for the audit read to check.",
  PROCESSING_ERROR: "A read failed or its output was not in the expected format, so a person must look.",
  NO_FROZEN_POLICY: "No policy file was loaded, so nothing can be accepted.",
};

/** Plain words for any reason code. Rare parser and reader codes share a prefix. */
export function reason(code: string): string {
  if (REASON[code]) return REASON[code];
  const read = { AUDIT: "audit read", SUMMARY: "summary read", REREAD: "cropped re-read" }[code.split("_")[0]];
  if (read) return `The ${read} failed or returned output that could not be used.`;
  if (code.startsWith("AMOUNT_")) return "The printed amount could not be turned into one clear number.";
  if (code.startsWith("PARSE_")) return "The model's output was not in the expected format.";
  return "Reported by the reader.";
}
