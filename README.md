# davorko.net

Osobna stranica Davora Konjikušića, složena po uzoru na falaatelier.com: ime lijevo, trenutna stranica desno, radovi razbacani po mreži s puno bjeline, tekst serije na dnu, klik na fotografiju je povećava, a "info" (About + References) je u dva stupca.

## Uređivanje

1. **app.pagescms.org** → prijava GitHubom → repozitorij **davorko**.
2. **Works**, **Other works** i **Books** su zasebni popisi. Klikni rad da ga otvoriš; **Novi rad** dodaje novi. Svaki rad ima naslov, redoslijed, godinu, podatke, tekst, fotografije, potpise i video.
3. **Redoslijed**: manji broj ide prije. Radovi su numerirani 10, 20, 30…, pa se novi ubacuje između (npr. 15).
4. **About** i **References**: rubrike životopisa. Red koji počinje godinom (npr. `2024 Naslov izložbe, galerija, grad`) dobiva godinu u lijevom stupcu.
5. **Save**, i za 2–3 minute promjena je na stranici.

Fotografije se nakon spremanja same smanje za web (najviše 2500 px, JPEG 85 %).

## Datoteke

- `index.html` – izgled i ponašanje stranice
- `content/works/`, `content/other-works/`, `content/books/` – jedan rad = jedna datoteka
- `content/about.json`, `content/references.json` – About i References
- `data/` – slaže se automatski pri objavi (`.github/scripts/build_data.py`), ne uređuje se ručno
- `images/` – fotografije, `files/` – PDF-ovi
- `.pages.yml` – postavke admina
- `.github/workflows/objava.yml` – smanjivanje fotografija i objava
