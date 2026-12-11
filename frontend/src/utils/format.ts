const WORDS = ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten'];

export const numberWord = (n: number) => WORDS[n] ?? String(n);

export const plural = (n: number, word: string, count: string | number = n) =>
  `${count} ${word}${n === 1 ? '' : 's'}`;

export const percent = (done: number, total: number) =>
  total > 0 ? Math.min(100, Math.round((done / total) * 100)) : 0;
