/* Browser storage can be blocked or full. The app must keep working without it,
   so every access goes through these two functions. */

export function readStored(storage, key, fallback) {
  try {
    const raw = window[storage].getItem(key);
    return raw === null ? fallback : JSON.parse(raw);
  } catch {
    return fallback;
  }
}

export function writeStored(storage, key, value) {
  try {
    window[storage].setItem(key, JSON.stringify(value));
  } catch {
    // Nothing to do: the value simply is not remembered.
  }
}
