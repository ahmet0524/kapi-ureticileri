# cihanpandoor.com — Astro (WordPress'ten taşındı)

WordPress sitesinin (Archicon teması + Elementor/WPBakery + qTranslate-X) statik Astro kopyası.
Görünüm, tema CSS/JS dosyaları aynen kullanıldığı için orijinale çok yakındır.
**Tüm URL'ler WordPress ile aynıdır**, dil sürümleri dahil.

## URL yapısı

| Dil | Adres | Not |
|---|---|---|
| İngilizce (varsayılan) | `/slug/` | x-default |
| Türkçe | `/tr/slug/` | |
| Arapça | `/ar/slug/` | `dir="rtl"` |
| `/en/slug/` | → `/slug/` 301 | WordPress'te de köke gidiyordu |

Görseller de aynı yollarda: `/wp-content/uploads/...` (Google Görseller'deki adresler kırılmaz).

Her sayfada self-canonical + `hreflang` (tr, en, ar, x-default) üretilir.
Sitemap'ler Yoast ile aynı adlarla: `/sitemap_index.xml`, `/page-sitemap.xml`, `/post-sitemap.xml`, `/portfolio-item-sitemap.xml` ...

## Klasörler

```
src/
  pages/[...slug].astro   tüm sayfalar bu tek rotadan üretilir
  pages/[name].xml.ts     sitemap'ler
  layouts/WpLayout.astro  <head> (title, canonical, hreflang) + tema iskeleti
  lib/wp.ts               veri okuma yardımcıları
  wp/
    pages.json            her URL için: dil, başlık, açıklama, robots, head/tail blokları
    blocks.json           sayfalarda tekrar eden <link>/<style>/<script> blokları
    chrome/*.html         header ve footer (dil başına)
    content/{en,tr,ar}/   sayfa içerikleri (düz HTML — buradan düzenlenir)
    sitemaps.json         sitemap grupları
public/
  wp-content/, wp-includes/   tema, eklenti ve yüklenen dosyalar (WordPress ile aynı yollar)
  _redirects                  Netlify kalıcı yönlendirmeleri
  cp-static.js / .css         aktif menü + form gönderimi
scripts/wp-import/        WordPress'ten yeniden içe aktarma betikleri
```

## İçerik düzenleme

- Metin/görsel değişikliği: `src/wp/content/<dil>/<slug>.html` dosyasını düzenleyin.
- Başlık / meta açıklama: `src/wp/pages.json` içindeki ilgili kayıt (`title`, `description` ve `head` bloklarındaki meta).
- Menü / footer: `src/wp/chrome/` altındaki dosyalar (her dil için ayrı; `{{ALT_TR}}` gibi yer tutucular dil bağlantılarıdır).

## Formlar

İletişim (Contact Form 7) ve Teklif Al (Elfsight) formları aynı görünümle statik forma çevrildi ve
[Web3Forms](https://web3forms.com) ile gönderilir. Anahtar `.env` içinde:

```
PUBLIC_WEB3FORMS_KEY=...
```

Barındırma panelinde (Netlify/Vercel) de aynı ortam değişkeni tanımlı olmalı. E-postalar, anahtarın
bağlı olduğu Web3Forms hesabındaki adrese gider.

## Komutlar

```sh
npm install
npm run dev       # http://localhost:4321
npm run build     # dist/
npm run preview
```

## WordPress'ten yeniden içe aktarma

WordPress kapatılmadan önce içerik güncellenirse:

```sh
python scripts/wp-import/crawl.py  <tmp>            # <tmp>/seeds.txt: sitemap URL'leri
python scripts/wp-import/assets.py <tmp> public
python scripts/wp-import/convert.py <tmp> .
```

(Python 3 + `requests beautifulsoup4 lxml truststore` gerekir.)
