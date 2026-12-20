export type Status = "accept" | "review" | "abstain";
export type Dec = { status: Status; minor: number | null; unit: string | null; reason_codes: string[]; risk: number | null; candidates: number[] };
export type Row = { label: string; raw: string | null; role: string; minor: number | null; unit: string | null; problem: string | null };
export type Arith = {
  parse_error?: string; state?: string; rows?: Row[]; printed_payable?: number | null;
  total_check?: "pass" | "fail" | "unknown"; payable_check?: "pass" | "fail" | "unknown";
  payable_expected?: number | number[]; total_note?: string; no_payable_row?: boolean;
} | null;
export type Read = { prompt: string; crop: number[] | null; output: string | null; error: string | null; elapsed_s: number | null; new_tokens: number | null; truncated: boolean | null };
export type Outcome = "correct_accept" | "wrong_accept" | "review" | "abstain";
export type Case = {
  id: string; set: "stress_fresh" | "intl_fresh"; image: string; original?: string; dimensions?: number[]; page_sha256: string;
  answer_key: { kind: string; minor: number | null; unit: string | null; scenario: string; corruption: string; family: string; locale: string | null };
  decisions: Record<"B0" | "B1" | "V1" | "V2" | "V3", Dec>; v3code: Dec;
  outcome: Outcome; outcome_v3code: Outcome; caught_by_v4: boolean; needless_review: boolean;
  reads: Read[]; arithmetic: { B1: Arith; A2: Arith };
};
export type Variant = { accepted: number; wrong_accepted: number; review: number; abstain: number; coverage: number;
  accepted_accuracy: number | null; accepted_accuracy_ci95: [number, number]; silent_error_rate: number; silent_error_ci95: [number, number] };
export type Run = { version: string; group: string; name: string; label: string; kind: string; N: number; kinds: Record<string, number>;
  variants: Record<string, Variant>; paired: { a: string; b: string; wrong_only_a: number; wrong_only_b: number; p_exact_mcnemar: number }[] };
export type Bundle = {
  charts?: Record<string,string>;
  label: string;
  provenance: { model: string; revision: string; decoding: Record<string, unknown>; gpu: string; torch: string; transformers: string;
    policy: string; policy_sha256: string; threshold: number; calibration_accepted: number; spend_usd_total: number; spend_note: string };
  featured: { caught: string; failure: string }; runs: Run[]; cases: Case[];
};
