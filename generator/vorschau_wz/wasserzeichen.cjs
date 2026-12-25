// Legt das Bildungsmanufaktur-Wasserzeichen (Stil wie bei eduki) über eine Seitenvorschau.
// Aufruf: node wasserzeichen.cjs <seite.png> <ausgabe.jpg>   (Ausgabe 672 x 950, quer 950 x 672, JPG)
const { chromium } = require('playwright');
const { readFileSync } = require('node:fs');
const path = require('node:path');
const [,, inFile, outFile] = process.argv;
const HIER = __dirname;
const font = readFileSync(path.join(HIER, '..', '..', 'site', 'assets', 'fonts', 'fredoka.woff2')).toString('base64');
const png = readFileSync(inFile);
const QUER = png.readUInt32BE(16) > png.readUInt32BE(20); // Querformat bleibt Querformat
const W = QUER ? 950 : 672, H = QUER ? 672 : 950, TEXT = 'Bildungsmanufaktur';
// große Stempel: x, y (Mitte, in %), Winkel
const STEMPEL = [[36, 14, -28], [66, 36, -24], [34, 58, -30], [66, 80, -26]];
const kachel = [];
for (let r = -2; r < 11; r++) for (let c = -1; c < 3; c++)
  kachel.push(`<span style="left:${c * 46 + (r % 2 ? 23 : 0) - 10}%;top:${r * 8 + 2}%">${TEXT}</span>`);
const img = 'data:image/png;base64,' + png.toString('base64');
const html = `<html><head><style>
@font-face{font-family:F;src:url(data:font/woff2;base64,${font}) format("woff2");font-weight:300 700}
body{margin:0;width:${W}px;height:${H}px;position:relative;overflow:hidden;background:#fff}
img{position:absolute;inset:0;width:100%;height:100%;object-fit:fill}
.k{position:absolute;inset:-30%;transform:rotate(-28deg)}
.k span{position:absolute;font:700 40px F;color:#262830;opacity:.13;white-space:nowrap;letter-spacing:1px}
.s{position:absolute;font:700 ${Math.round(672 * 0.068)}px F;color:#262830;opacity:.45;white-space:nowrap;transform:translate(-50%,-50%) rotate(var(--w));letter-spacing:1px}
</style></head><body><img src="${img}">
<div class="k">${kachel.join('')}</div>
${STEMPEL.map(([x, y, w]) => `<div class="s" style="left:${x}%;top:${y}%;--w:${w}deg">${TEXT}</div>`).join('')}
</body></html>`;
(async () => {
const b = await chromium.launch();
const p = await b.newPage({ viewport: { width: W, height: H } });
await p.setContent(html); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(300);
await p.screenshot({ path: outFile, type: 'jpeg', quality: 86 });
await b.close();
})();
