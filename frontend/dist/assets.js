export function aboSettaLogo(className = '') {
  return `<img class="${className}" src="/abo-setta-logo.webp" width="48" height="48" alt="">`;
}

export const companyName = '<bdi dir="ltr" data-company-name>HVIA</bdi>';

// Illustrative assets are editorial and have no SKU association.
export const coverAssets = Object.fromEntries(['textiles', 'embellishments', 'fasteners'].map(id => [id, {
  id: `cover-${id}`, category: id,
  source: 'Generated editorial illustration',
  rights: 'Generated for this application',
  small: `/cover-${id}-320.webp`, large: `/cover-${id}-640.webp`,
}]));
