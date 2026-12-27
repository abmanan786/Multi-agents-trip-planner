const whole = new Intl.NumberFormat('en-PK', { maximumFractionDigits: 0 });
const withPaisa = new Intl.NumberFormat('en-PK', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const format = (amount) => (Number.isInteger(amount) ? whole : withPaisa).format(amount);

/** 80000 becomes "PKR 80,000". It only formats; amounts are always calculated by the backend. */
export function formatCurrency(amount) {
  return typeof amount === 'number' ? `PKR ${format(amount)}` : 'Not available';
}

/** "80,000 rupees" becomes 80000; an empty field becomes undefined. */
export function parseAmount(text) {
  const digits = text.replace(/\D/g, '').slice(0, 9);
  return digits ? Number(digits) : undefined;
}

export function formatAmount(amount) {
  return typeof amount === 'number' && !Number.isNaN(amount) ? format(amount) : '';
}
