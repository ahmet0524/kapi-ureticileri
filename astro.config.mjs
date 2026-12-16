// cihanpandoor.com: WordPress'ten taşınan statik Astro sitesi.
// URL yapısı WordPress (qTranslate-X) ile birebir aynı:
//   /slug/      -> İngilizce (varsayılan dil)
//   /tr/slug/   -> Türkçe
//   /ar/slug/   -> Arapça
//   /en/slug/   -> 301 ile /slug/ adresine (public/_redirects + vercel.json)
import { defineConfig } from 'astro/config';

export default defineConfig({
  site: 'https://www.cihanpandoor.com',
  output: 'static',
  trailingSlash: 'always',
  build: {
    format: 'directory',
    assets: '_astro',
  },
  // WordPress HTML'i olduğu gibi basılıyor; Astro sıkıştırması boşlukları bozmasın.
  compressHTML: false,
});
