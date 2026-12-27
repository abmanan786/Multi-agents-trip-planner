/** "free_time" becomes "Free time" */
export function humanize(value) {
  const text = String(value ?? '').replaceAll('_', ' ');
  return text.charAt(0).toUpperCase() + text.slice(1);
}

/** plural(2, 'day') becomes "2 days" */
export const plural = (count, word) => `${count} ${word}${count === 1 ? '' : 's'}`;
