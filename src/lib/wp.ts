// WordPress'ten içe aktarılan verilere erişim.
// Veriler scripts/wp-import/convert.py ile üretilir (src/wp/ klasörü).
import pagesData from '../wp/pages.json';
import blocksData from '../wp/blocks.json';
import sitemapsData from '../wp/sitemaps.json';

export type Lang = 'en' | 'tr' | 'ar';

export interface WpPage {
  path: string;          // tam URL yolu, ör. /tr/teklif-al/
  lang: Lang;
  base: string;          // dil öneki olmadan yol, ör. /teklif-al/
  htmlLang: string;
  dir: string | null;
  bodyAttrs: Record<string, string>;
  title: string;
  description: string;
  robots: string;
  head: string[];        // blocks.json anahtarları
  before: string;        // src/wp/chrome/<id>.html (header)
  after: string;         // src/wp/chrome/<id>.html (footer)
  tail: string[];        // blocks.json anahtarları (body sonu script/stilleri)
  content: string;       // src/wp/content/<lang>/<slug>.html
  alternates: Lang[];
}

export const SITE = 'https://www.cihanpandoor.com';
export const pages = pagesData as WpPage[];
export const blocks = blocksData as Record<string, string>;
export const sitemaps = sitemapsData as Record<string, { base: string; lastmod: string | null }[]>;

const contentFiles = import.meta.glob('../wp/content/**/*.html', { query: '?raw', import: 'default', eager: true }) as Record<string, string>;
const chromeFiles = import.meta.glob('../wp/chrome/*.html', { query: '?raw', import: 'default', eager: true }) as Record<string, string>;

export const content = (p: WpPage) => contentFiles[`../wp/content/${p.content}`] ?? '';
export const chrome = (id: string) => chromeFiles[`../wp/chrome/${id}.html`] ?? '';

/** Bir sayfanın verilen dildeki URL yolu (İngilizce kökte yaşar). */
export const langPath = (lang: Lang, base: string) => (lang === 'en' ? base : `/${lang}${base}`);

/** hreflang kodları: WordPress ile aynı (tr, en, ar) + x-default = İngilizce. */
export function alternates(p: WpPage) {
  const list = p.alternates.map((l) => ({ hreflang: l, href: SITE + langPath(l, p.base) }));
  if (p.alternates.includes('en')) list.push({ hreflang: 'x-default', href: SITE + p.base });
  return list;
}
