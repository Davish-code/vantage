const cache = new Map();

/**
 * Fetch a data layer JSON by name, trying the API first then static fallbacks.
 * Mirrors web/index.html get().
 */
export async function get(name) {
  if (cache.has(name)) return cache.get(name);
  const urls = [
    `/api/layers/${name}`,
    `data/app/${name}.json`,
    `/static/data/${name}.json`,
  ];
  for (const url of urls) {
    try {
      const res = await fetch(url);
      if (res.ok) {
        const data = await res.json();
        cache.set(name, data);
        return data;
      }
    } catch (_) {
      // Try next fallback URL
    }
  }
  throw new Error(`cannot load ${name}`);
}

/**
 * Format a number using Indian digit grouping (e.g. 4,76,964).
 */
export function fmt(n, decimals = 0) {
  if (n === null || n === undefined || Number.isNaN(Number(n))) return "–";
  const val = Number(n);
  if (decimals === 0) {
    return Math.round(val).toLocaleString("en-IN");
  }
  return val.toLocaleString("en-IN", {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  });
}

/**
 * Format a percentage value (e.g. 50.8% or 38%).
 * Pass fromShare=true when input is in [0, 1].
 */
export function fmtPct(n, decimals = 0, fromShare = false) {
  if (n === null || n === undefined || Number.isNaN(Number(n))) return "–";
  const val = fromShare ? Number(n) * 100 : Number(n);
  return `${val.toFixed(decimals)}%`;
}
