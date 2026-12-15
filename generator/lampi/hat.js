const { chromium } = require('playwright');
(async () => {
  const [,, svgFile, out, w, h] = process.argv;
  const svg = require('fs').readFileSync(svgFile, 'utf8');
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: +w, height: +h } });
  await p.setContent(`<html><body style="margin:0;background:transparent">${svg}</body></html>`);
  await p.screenshot({ path: out, omitBackground: true }); await b.close();
})();
