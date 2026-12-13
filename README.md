# Bildungsmanufaktur – Shop

Statische Shop-Seite für bildungsmanufaktur.shop (Hosting: Netlify).

- `site/` – fertige Website (wird von Netlify veröffentlicht)
- `generator/` – Python-Generator: `python3 generator/build.py` erzeugt `site/` neu
  - `eduki_katalog.tsv` – alle Materialien (ID, Titel, Umfang, Preis, Cover)
  - `beschreibungen.json` – Produkttexte
  - `katalog.py` – Zuordnung von Stufe, Fach, Art und Preis (Schullizenz = Einzelpreis × 3)

### Willkommensmail in Brevo

Die Shop-Anmeldung nutzt bereits „Double Opt-in“. Brevo nimmt die Adresse nach dem Klick auf den Bestätigungslink in die Liste „Shop-Newsletter“ auf.

Zur Freigabe in Brevo die Automation „Willkommensnachricht“ für neu hinzugefügte Kontakte dieser Liste einrichten. Den erneuten Eintritt deaktivieren und als einzige Aktion eine E-Mail mit dem Betreff „Deine vier Waldtier-Arbeitsblätter“ und dem Inhalt aus [newsletter-willkommen.html](generator/newsletter-willkommen.html) hinterlegen. Der Abmeldelink wird von Brevo eingesetzt. Die Automation erst mit der Shop-Freigabe aktivieren. Vorhandene Kontakte bleiben außerhalb dieses Ablaufs.
