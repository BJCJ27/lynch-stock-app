// Show "N/A" for missing values, otherwise the value plus an optional suffix.
export function fmt(value, suffix = "") {
  return value === null || value === undefined ? "N/A" : `${value}${suffix}`;
}

// Lynch verdict for a stock: growth should beat P/E (PEG under 1).
export function lynchVerdict(stock) {
  if (stock.peg_ratio === null || stock.peg_ratio === undefined) {
    return { pass: false, text: "PEG can't be computed (no P/E, or growth is zero or negative)." };
  }
  if (stock.meets_lynch_target) {
    return { pass: true, text: "Growth beats P/E (PEG under 1): meets Lynch's target." };
  }
  return { pass: false, text: "Growth is below P/E (PEG 1 or higher): misses Lynch's target." };
}
