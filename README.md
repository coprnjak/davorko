# davorko.net

Osobna stranica Davora Konjikušića, složena po uzoru na thomasruff.com: uokvireno ime, izbornik s debelom crtom, popis radova kao mreža ili popis, stranica serije s otvarajućim tekstom i povećanjem fotografija.

## Uređivanje

1. **app.pagescms.org** → prijava GitHubom → repozitorij **davorko**.
2. **Radovi**: svaki rad ima naslov, mjesto prikaza (Works, Other works ili Books), godinu, podatke, tekst, fotografije, potpise i video.
3. **About i References**: rubrike životopisa. Red koji počinje godinom (npr. `2024 Naslov izložbe, galerija, grad`) dobiva godinu u lijevom stupcu.
4. **Save**, i za 2–3 minute promjena je na stranici.

Fotografije se nakon spremanja same smanje za web (najviše 2500 px, JPEG 85 %).

## Datoteke

- `index.html` – izgled i ponašanje stranice
- `data/works.json` – radovi, ostali radovi i knjige
- `data/site.json` – ime, About, References
- `images/` – fotografije, `files/` – PDF-ovi
- `.pages.yml` – postavke admina
- `.github/workflows/objava.yml` – smanjivanje fotografija i objava
