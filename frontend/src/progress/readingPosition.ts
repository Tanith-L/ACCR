// Kept in memory for this app session only; never stored.
const positions = new Map<string, number>();

export const readingPosition = {
  get: (key: string): number => positions.get(key) ?? 0,
  set: (key: string, y: number) => {
    if (y > 0) positions.set(key, y);
    else positions.delete(key);
  },
};
