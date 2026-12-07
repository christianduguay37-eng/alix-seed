# Catalogue Exhaustif des Sources Web Scientifiques & Encyclopédiques Vérifiées HTTP 200 (Alix V10.6)

Toutes les sources ci-dessous ont été testées en direct depuis le poste local (**HTTP 200 OK**, zéro clé payante, zéro CAPTCHA, zéro auth, données structurées JSON/XML).

| # | Source | Hôte whitelisté | Langues | Latence mesurée | Contenu & Force | Statut dans `alix_source_web.py` |
| :-: | :--- | :--- | :---: | :---: | :--- | :--- |
| 1 | **StackExchange Sciences** (Physics, Biology, Chemistry, Economics, Philosophy, History, CS, Astronomy) | `api.stackexchange.com` | EN | ~720 ms | Vraies questions *Why/How* votées + corps complets | Mineur actif |
| 2 | **Wikipédia FR live** | `fr.wikipedia.org` | FR | ~1348 ms | 2,6 M articles FR vivants (intros + définitions) | Mineur + Corroboration FR |
| 3 | **Wikipédia EN live** | `en.wikipedia.org` | EN | ~1373 ms | 6,9 M articles EN vivants | Corroboration EN |
| 4 | **Wikiversité FR** | `fr.wikiversity.org` | FR | ~1246 ms | Cours universitaires ouverts FR | Whitelist active |
| 5 | **Wikiversity EN** | `en.wikiversity.org` | EN | ~1258 ms | Cours universitaires ouverts EN | Whitelist active |
| 6 | **Wikilivres FR** | `fr.wikibooks.org` | FR | ~1235 ms | Manuels ouverts FR | Whitelist active |
| 7 | **Wikibooks EN** | `en.wikibooks.org` | EN | ~1257 ms | Manuels ouverts EN | Whitelist active |
| 8 | **ArXiv live** | `export.arxiv.org` | EN | ~1347 ms | Prépublications 2025–2026 (`cs.AI`, `quant-ph`, `physics`, `q-bio`, `econ`, `astro-ph`, `cond-mat`) | Mineur actif |
| 9 | **bioRxiv live** | `api.biorxiv.org` | EN | ~1517 ms | Prépublications biologie & médecine récentes | Whitelist active |
| 10 | **DOAJ** (Directory of Open Access Journals) | `doaj.org` | EN / FR | ~3555 ms | Millions d'articles peer-reviewed open-access + résumés | Mineur + Corroboration EN/FR |
| 11 | **HAL France** (CNRS / INRIA / Universités FR) | `api.archives-ouvertes.fr` | FR / EN | ~4932 ms | Plus grande archive scientifique francophone ouverte | Mineur + Corroboration FR |
| 12 | **CrossRef** | `api.crossref.org` | EN / FR | ~7001 ms | 150 M+ DOIs & résumés scientifiques mondiaux | Corroboration secours EN/FR |
| 13 | **DataCite** | `api.datacite.org` | EN / FR | ~4977 ms | Travaux, thèses & jeux de données scientifiques | Whitelist active |
| 14 | **PubMed (NCBI E-utilities)** | `eutils.ncbi.nlm.nih.gov` | EN | ~3474 ms | 37 M+ articles biomédicaux & neurosciences | Whitelist active |
| 15 | **PubChem (NCBI)** | `pubchem.ncbi.nlm.nih.gov` | EN | ~3228 ms | Propriétés et descriptions moléculaires/chimiques | Whitelist active |
| 16 | **OpenAlex** *(avec cooldown auto 180 s si 429)* | `api.openalex.org` | EN / FR | ~1260 ms | 250 M+ articles peer-reviewed toutes disciplines | Corroboration (basculé auto si 429) |
| 17 | **Wikidata** *(référentiel entités)* | `www.wikidata.org` | MULTI | ~1281 ms | 110 M+ entités structurées | Vérifié HTTP 200 (réserve) |
| 18 | **DBpedia** *(référentiel encyclopédique)* | `lookup.dbpedia.org` | EN | ~3240 ms | Extraits structurés Wikipédia | Vérifié HTTP 200 (réserve) |
| 19 | **OpenLibrary** *(livres académiques)* | `openlibrary.org` | EN / FR | ~3250 ms | Catalogue mondial de livres | Vérifié HTTP 200 (réserve) |
| 20 | **Bing Web RSS / Bing News RSS / Google News RSS** | `www.bing.com` / `news.google.com` | EN / FR | ~800 ms | Découverte web ouvert & presse (via `alix_web_ouvert.py`, élagué par `distinct_domains >= 2`) | Connecteur séparé `alix_web_ouvert.py` |

## Exclues (non retenues dans le pool)
- **DuckDuckGo Lite** : renvoie `HTTP 202` (barrière anti-bot — jamais contournée).
- **EuropePMC** : timeout > 10 s sur ce réseau.
- **Semantic Scholar** : `HTTP 429` sans clé dédiée.

## Protections déterministes appliquées sur TOUTES les sources (V10.6)
1. **Cooldown adaptatif 180 s par hôte** : si un hôte renvoie `HTTP 429`, il est mis en pause automatiquement et les autres sources prennent le relais sans attendre.
2. **Négation-d'abord (`RE_REFUTE_STRONG ➔ REL_CONTREDIT`)** : empêche toute phrase négative (*« does not cause »*, *« ne guérit pas »*, *« aucune preuve »*) de créer une fausse arête causale positive.
3. **Garde `G8` sur chiffres uniquement (`\d`)** : bloque `Zorblax-999` / `Bliblou-77`, laisse passer `lithium-ion` / `sous-marins` / `post-quantum`.
4. **Gardes `G9` + `G9c` + `G9-Learn` + Porte Horus Canari (`12/12`, `10/10`, `12/12`) + Auto-Rollback + Compaction LSM**.
