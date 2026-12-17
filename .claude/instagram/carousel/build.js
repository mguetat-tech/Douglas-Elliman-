// Carrousel Instagram 1080x1350 au style des reels de Mathias Guetat.
// Usage : node build.js slides.json <dossier-photos> <dossier-sortie>
// slides.json : [{ "img": "terrace.jpg", "label": "Megève · Douglas Elliman",
//                  "title": "New price in<br>Megève village", "sub": "4 bedrooms · ...",
//                  "pos": "center", "top": 300, "dark": false, "size": 88 }, ...]
// Style (validé le 2026-12-17) : photo plein cadre, bandeau gris transparent centré,
// petite ligne en capitales espacées, titre serif blanc centré, signature Douglas Elliman en bas.
// Pas de panneau noir, pas d'accent doré.
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');
const [slidesFile, imgDir, outDir] = process.argv.slice(2);
const slides = JSON.parse(fs.readFileSync(slidesFile, 'utf8'));
const N = slides.length;
const url = (f) => 'file://' + path.resolve(imgDir, f);

const html = `<html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@500;600&family=Inter:wght@300;400&display=block" rel="stylesheet">
<style>
*{margin:0;padding:0;box-sizing:border-box}
body{background:#000;font-variant-numeric:lining-nums}
.s{width:1080px;height:1350px;position:relative;overflow:hidden;background-size:cover;background-repeat:no-repeat;color:#fff;font-family:Inter,sans-serif}
.band{position:absolute;left:0;right:0;background:rgba(60,60,60,.55);text-align:center;padding:46px 70px 54px}
.lb{font-size:28px;letter-spacing:.32em;text-transform:uppercase;font-weight:300;margin-bottom:20px}
.h{font-family:'Cormorant Garamond',serif;font-weight:500;line-height:1.12}
.sub{margin-top:22px;font-size:30px;font-weight:300;opacity:.95}
.wm{position:absolute;left:0;right:0;bottom:70px;text-shadow:0 1px 14px rgba(0,0,0,.55),0 0 3px rgba(0,0,0,.35);text-align:center;font-family:'Cormorant Garamond',serif;font-size:50px;opacity:.85;line-height:1}
.wm span{display:block;font-family:Inter;font-size:16px;letter-spacing:.3em;margin-top:6px;padding-left:220px}
.pg{position:absolute;right:50px;top:44px;text-shadow:0 1px 8px rgba(0,0,0,.6);font-size:24px;opacity:.8}
</style></head><body>${slides.map((s, i) => {
  const bg = (s.dark ? 'linear-gradient(rgba(0,0,0,.55),rgba(0,0,0,.55)),' : '') + `url(${url(s.img)})`;
  return `<div class="s" style="background-image:${bg};background-position:${s.pos || 'center'}">
 <div class="band" style="top:${s.top || 300}px"><div class="lb">${s.label || ''}</div>
 <div class="h" style="font-size:${s.size || 88}px">${s.title}</div>${s.sub ? `<div class="sub">${s.sub}</div>` : ''}</div>
 <div class="wm">Douglas Elliman<span>FRANCE</span></div><div class="pg">${i + 1}/${N}</div></div>`;
}).join('')}</body></html>`;

(async () => {
  fs.mkdirSync(outDir, { recursive: true });
  const htmlPath = path.resolve(outDir, 'carousel.html');
  fs.writeFileSync(htmlPath, html);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1080, height: 1350 }, deviceScaleFactor: 1 });
  await p.goto('file://' + htmlPath, { waitUntil: 'networkidle' });
  await p.evaluate(() => document.fonts.ready);
  const els = await p.$$('.s');
  for (let i = 0; i < els.length; i++) {
    await els[i].screenshot({ path: path.join(outDir, `slide-${String(i + 1).padStart(2, '0')}.jpg`), type: 'jpeg', quality: 92 });
  }
  console.log(els.length, 'slides ->', outDir);
  await b.close();
})();
