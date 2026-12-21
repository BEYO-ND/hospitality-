export interface FuzzyMatch {
  /** Lower is better: shorter match span starting earlier in the text. */
  score: number;
  /** Indices of matched characters in the original text. */
  indices: number[];
}

/** Subsequence match, e.g. "fin" matches "Finance" at indices [0,1,2]. */
export function fuzzyMatch(text: string, query: string): FuzzyMatch | null {
  const haystack = text.toLowerCase();
  const needle = query.toLowerCase().trim();
  if (!needle) {
    return { score: 0, indices: [] };
  }
  const indices: number[] = [];
  let cursor = 0;
  for (const char of needle) {
    const found = haystack.indexOf(char, cursor);
    if (found === -1) {
      return null;
    }
    indices.push(found);
    cursor = found + 1;
  }
  const span = indices[indices.length - 1] - indices[0] + 1;
  return { score: span - needle.length + indices[0] * 0.1, indices };
}
