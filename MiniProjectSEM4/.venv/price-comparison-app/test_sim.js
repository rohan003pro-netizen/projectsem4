const NOISE_WORDS = new Set(["mobile", "smartphone", "phone", "add", "compare", "to", "with", "for"]);

function tokenize(name) {
  return (name || "")
    .toLowerCase()
    .replace(/(\d+)\s*(gb|mb|tb|mm|inch|kg|g|ml|l)/gi, "$1 $2")
    .replace(/[^\w\s]/g, " ")
    .replace(/\s+/g, " ")
    .trim()
    .split(" ")
    .filter((w) => w.length > 0 && !NOISE_WORDS.has(w));
}

function textSimilarity(a, b) {
  const ta = new Set(tokenize(a));
  const tb = new Set(tokenize(b));
  if (ta.size === 0 && tb.size === 0) return 1;
  if (ta.size === 0 || tb.size === 0) return 0;
  let intersect = 0;
  for (const w of ta) if (tb.has(w)) intersect++;

  const dice = (2 * intersect) / (ta.size + tb.size);
  const containment = intersect / Math.min(ta.size, Math.max(1, tb.size));

  return Math.max(dice, containment);
}

const amazon = "Blaze Dragon (Midnight Mist, 4+4*GB RAM, 128 GB)|Snapdragon 4Gen2 | 120Hz Refresh Rate | UFS 3.1 Storage | 50MP AI Camera";
const flipkart = "LAVA Blaze 5G (Glass Dragon, 128 GB)";

console.log("Amazon vs Flipkart:", textSimilarity(amazon, flipkart));
