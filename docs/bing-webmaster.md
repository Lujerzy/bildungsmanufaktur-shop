# Bing Webmaster Tools einrichten (ca. 5 Minuten)

Im Shop ist dafür nichts zu ändern. Die Sitemap https://bildungsmanufaktur.shop/sitemap.xml ist bereits fertig, und die Search Console ist bestätigt.

Das muss Lukas selbst machen (Anmeldung mit dem Google-Konto, das auch die Search Console nutzt):

1. https://www.bing.com/webmasters öffnen und mit dem Google-Konto anmelden.
2. „Aus der Google Search Console importieren“ wählen und der Freigabe zustimmen.
3. Die Seite `bildungsmanufaktur.shop` auswählen und „Importieren“ klicken. Damit ist sie ohne weiteren Code bestätigt.
4. Unter „Sitemaps“ prüfen, dass `https://bildungsmanufaktur.shop/sitemap.xml` steht. Falls nicht, dort eintragen.
5. Nach 1–2 Tagen unter „Sitemaps“ nachsehen, ob Bing die Adressen gelesen hat.

Falls der Import nicht klappt: In Bing „Seite manuell hinzufügen“, dann die Bestätigung per DNS wählen. Bing zeigt einen CNAME-Eintrag, der im Cloudflare-Dashboard unter DNS als Eintrag (Proxy aus) angelegt wird.

Hinweis: Mit Bing sind auch DuckDuckGo und Ecosia leichter zu erreichen, weil sie teils auf Bing-Daten zugreifen.
