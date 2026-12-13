// Helpers the generated boards use.

const cache = new Map();

// An inline style string, such as "left: 40px; opacity: 1", as a React style object.
export function css(text) {
  let out = cache.get(text);
  if (out) return out;
  out = {};
  for (const decl of text.split(';')) {
    const at = decl.indexOf(':');
    if (at < 0) continue;
    const prop = decl.slice(0, at).trim();
    const value = decl.slice(at + 1).trim();
    if (!prop) continue;
    const key = prop.startsWith('--') ? prop : prop.replace(/^-webkit-/, 'Webkit-').replace(/-([a-z])/g, (m, c) => c.toUpperCase());
    out[key] = value;
  }
  if (cache.size > 5000) cache.clear();
  cache.set(text, out);
  return out;
}

// A click handler for an href="#" link: it stays on the page.
export function pd(fn) {
  return (e) => {
    e.preventDefault();
    if (fn) fn(e);
  };
}
