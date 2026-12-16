// Yoast ile aynı dosya adlarıyla sitemap'ler: /sitemap_index.xml, /page-sitemap.xml, /post-sitemap.xml ...
// Her URL'nin tr/en/ar sürümleri hreflang (xhtml:link) ile listelenir.
import type { APIRoute } from 'astro';
import { pages, sitemaps, alternates, langPath, SITE } from '../lib/wp';

export function getStaticPaths() {
  return [
    { params: { name: 'sitemap_index' } },
    ...Object.keys(sitemaps).map((file) => ({ params: { name: file.replace(/\.xml$/, '') } })),
  ];
}

const xml = (body: string) =>
  new Response(`<?xml version="1.0" encoding="UTF-8"?>\n${body}`, {
    headers: { 'Content-Type': 'application/xml; charset=utf-8' },
  });

export const GET: APIRoute = ({ params }) => {
  const now = new Date().toISOString();

  if (params.name === 'sitemap_index') {
    const items = Object.entries(sitemaps)
      .map(([file, entries]) => {
        const last = entries.map((e) => e.lastmod).filter(Boolean).sort().pop() ?? now;
        return `<sitemap><loc>${SITE}/${file}</loc><lastmod>${last}</lastmod></sitemap>`;
      })
      .join('\n');
    return xml(`<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${items}\n</sitemapindex>`);
  }

  const entries = sitemaps[`${params.name}.xml`] ?? [];
  const urls: string[] = [];
  for (const entry of entries) {
    const variants = pages.filter((p) => p.base === entry.base && !/noindex/i.test(p.robots));
    for (const page of variants) {
      const alts = alternates(page)
        .map((a) => `<xhtml:link rel="alternate" hreflang="${a.hreflang}" href="${a.href}"/>`)
        .join('');
      urls.push(
        `<url><loc>${SITE}${langPath(page.lang, page.base)}</loc>${entry.lastmod ? `<lastmod>${entry.lastmod}</lastmod>` : ''}${alts}</url>`,
      );
    }
  }
  return xml(
    `<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n${urls.join('\n')}\n</urlset>`,
  );
};
