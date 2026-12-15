#!/bin/sh
# Erzeugt die Vorschauen 1.jpg-3.jpg eines Materials aus dem Heft-PDF.
# Aufruf: generator/vorschau_wz/bauen.sh <eduki-ID> <heft.pdf> <seite1> <seite2> <seite3>
# Seiten ohne Lösungen und Prüfungen wählen. Ergebnis: site/assets/vorschau/<ID>/
set -e
ID=$1; PDF=$2; shift 2
HIER=$(cd "$(dirname "$0")" && pwd); OUT="$HIER/../../site/assets/vorschau/$ID"; mkdir -p "$OUT"
n=1
for s in "$@"; do
  pdftoppm -f "$s" -l "$s" -scale-to-x 1344 -scale-to-y -1 -png "$PDF" "/tmp/wz_$ID"
  node "$HIER/wasserzeichen.cjs" "$(ls /tmp/wz_$ID-*.png | head -1)" "$OUT/$n.jpg"; rm -f /tmp/wz_$ID-*.png; n=$((n+1))
done
