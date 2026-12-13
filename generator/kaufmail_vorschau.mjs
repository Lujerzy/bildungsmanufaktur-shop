// Rendert die Kaufmail als Vorschau (HTML + Text), ohne etwas zu verschicken.
// Aufruf: node generator/kaufmail_vorschau.mjs <ausgabe-ordner>   (vorher python3 worker_bauen.py)
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
const hier = dirname(fileURLToPath(import.meta.url));
const ziel = process.argv[2] || join(hier, '..', 'kaufmail-vorschau');
mkdirSync(ziel, { recursive: true });
const mod = join(ziel, '_worker.mjs');
writeFileSync(mod, readFileSync(join(hier, '..', 'cloudflare', 'worker.js'), 'utf8') + '\nexport { kaufmail };\n');
const { kaufmail } = await import(pathToFileURL(mod).href);
const faelle = {
  'einzeln': { name: 'Maria Beispiel', posListe: [{ titel: 'Wissenspaket Dezember Grundschule – 9 Blätter', schul: false }] },
  'mehrere': { name: '', posListe: [{ titel: 'Großes Weihnachtspaket Kl. 5–6 – 24 Ideen', schul: true }, { titel: 'Escape Room Weihnachten Kl. 5–6 – 6 Stationen', schul: false }] },
};
for (const [n, f] of Object.entries(faelle)) {
  const m = kaufmail({ ...f, link: 'https://bm-downloads.lukas-jaskolka.workers.dev/d/cs_test_BEISPIEL' });
  writeFileSync(join(ziel, n + '.html'), m.html);
  writeFileSync(join(ziel, n + '.txt'), 'Betreff: ' + m.betreff + '\n\n' + m.text);
}
console.log('Vorschau in', ziel);
