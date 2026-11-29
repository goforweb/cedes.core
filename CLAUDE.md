# CLAUDE.md — cedes.core

## What is this project?

cedes.core is a Plone-based application for managing a database of economics-oriented documents (CeDES, UNamur). Documents are classified in a tree of themes and gathered in structured folders, so logged-in members (teachers) can browse them and build pedagogical studies. Some documents and every structured-folder PDF cost credits that members buy through a subscription.

The site id is `sitecedes`. The UI is in French: write new labels, messages and emails in French.

## Tech stack

- **Python 3** on **Plone 6** (version pinned in `buildout.cedes/base.cfg`)
- Many content types using **Dexterity**
- Build system: **zc.buildout** + **mr.developer** (`buildout.cedes/buildout.cfg` extends `dev.cfg` and `transmo.cfg`)
- Templates: **TAL/TALES** page templates (`.pt`); template overrides through **z3c.jbot** (`browser/jbot/`)
- PDF generation: **xhtml2pdf** (pisa) for structured-folder PDFs; **ghostscript** (page images to PDF) and **PyPDF2** (grouped articles) for belga.press imports
- Search/dashboard: **eea.facetednavigation**
- Likes: **cioppino.twothumbs**; home carousel: **ftw.slider**

## Key domain objects

| Object | Type | Description |
|--------|------|-------------|
| `PlanClassement` | Dexterity container (class `Theme`) | Root of the classification plan (`/sitecedes/plan`). Holds the faceted criteria every `Theme` uses. |
| `Theme` | Dexterity container | Node of the classification tree. Resources are classified under it; `cc_related` ("Voir aussi") links themes both ways. |
| Resource: `ArticleGratuit`, `ArticlePayant`, `SiteInternet`, `Statistiques`, `Audio`, `Video`, `Bibliographie`, `SequenceApprentissage` | Dexterity items sharing `IResource` (`content/resource.py`) | The documents, stored in `/sitecedes/ressources`. `ArticlePayant` is a PDF a member pays a credit to open. |
| `DossierStructure` | Folder | Structured folder (a pedagogical study) in `/sitecedes/dossiers-structures`, made of `Point`s. Sold as a generated PDF. |
| `Point` | Folder | Section of a `DossierStructure`, nestable. Lists resources in `cf_resources`. |
| `EmailContent` | Dexterity item | Member email or newsletter. `[header]`, `[footer]` and `[newsletter]` placeholders are replaced by `filters/email.py`. |
| Member | `CedesMemberData` adapter (`memberdata.py`) | Account with `member_type` (`CeDES Free` / `CeDES 100%`), credit balance, transactions `(uid, price, date)` and bills. |

## Conventions and gotchas

- **Schemas live in Python.** Each type's schema and class are in `content/*.py`, wired through a named `schema_policy` utility in `content/configure.zcml`; the FTI `model_source` stays empty. A new type needs: schema + class + schema policy in `content/`, an FTI in `profiles/default/types/`, an entry in `types.xml`, and its `view` in `browser/configure.zcml`.
- **Field prefixes** come from the former Archetypes types: `cr_` on resources, `cf_` on `Point`, `cc_` on `Theme`. Keep them on new fields.
- **Two-way relations are maintained by property setters.** `Resource.cr_points` stores nothing: it reads the back-references of `Point.cf_resources`, and setting it rewrites those Points. `Theme.cc_related` updates the related themes too. Change both through the property so the other side stays in sync.
- **`ds-kw-` keywords**: when the folder containing a `DossierStructure` has a `ds-kw-*` Subject, that keyword is copied to the Subject of every resource linked from its Points (`_compute_ds_subject`).
- **Faceted navigation**: adding a `Theme` enables faceted navigation with no criteria of its own; `adapters.ThemeCriteria` reads the criteria from `PlanClassement` (`faceted_conf/plan.xml`). Edit criteria there.
- **Hardcoded site paths**: relation widgets use `basePath` `/sitecedes/...` (`content/*.py`); the site id comes from the `SITE_ID` env var elsewhere.
- **Paying access**: a member can open an `ArticlePayant` or a `DossierStructure` PDF when a transaction for its UID exists (`check_viewable`); buying the PDF also records a 0-price transaction for every `ArticlePayant` inside.
- **Accounting is stubbed**: `CedesMemberData.bill_credits` always records a failed accounting and emails the managers; managers fix it by hand with `@@member-fix-failed-accounting`.
- **Mail**: `utils.send_mail` currently sends every email to `EXTRA_MAIL_TO` (`config.py`), whatever the recipient. In dev, `Products.PrintingMailHost` prints mails instead of sending them.
- **Night tasks run at startup**: every Zope process start calls `@@cedes-night-tasks` (`events.onZopeProcessStarting`), at most once a day. It sends reminder and expiry emails and resets expired credits.
- **Files outside the ZODB**: generated `DossierStructure` PDFs in `var/dossier-structure/<id>.pdf` (`@@generate_pdf` writes, `@@pdf` charges and serves); belga.press metadata (`metadatas.xml`), HTML, page images and PDFs by label, and backups in `var/belgapress/`. Importing `pisa.py`, `belgapress/config.py` or `config.py` needs the `BUILDOUT_DIR` and `INSTANCE_HOME` env vars, which the instance sets.
- **belga.press** (`belgapress/`): manager-only import of press articles as `ArticlePayant` (`@@belgapress_import`). Ported from `belgapress/` of `Products.cedes`, the Plone 4 version in production until cedes.core replaces it. `synchronize` gets an OAuth token from the Belga SSO with `curl` (the client secret comes from the `BELGAPRESS_AUTH_CLIENT_SECRET` env var), reads labels and articles from the API, downloads page images with `curl` and turns them into PDFs with `gs`.
- **Caching**: `cache.py` provides volatile cache keys; call `invalidate_cachekey_volatile_for(<name>)` when the cached data changes (e.g. `cedes.core.Theme` after a theme change). `monkey.py` adds RAM caching to Plone member and principal lookups.
- **Overrides**: `overrides.zcml` replaces the member data adapter, navigation and recent portlets, and the users/groups/principals vocabularies.
- **Migration**: `pipelines/` is the transmogrifier import from the former site, loaded only when `plone.app.transmogrifier` is installed (`transmo.cfg`). Its `README.rst` belongs to another project.
- **Upgrade steps** are functions in `upgrades.py`, registered with `genericsetup:upgradeStep` in `profiles.zcml`; bump the version in `profiles/default/metadata.xml` with each one. Import a single step with `runImportStepFromProfile(..., run_dependencies=False)`: dependencies run by default, so importing `plone.app.registry` also re-imports `typeinfo`, overwriting every type and hiding whether the step's own code works.

## Building & running

From the buildout root `buildout.cedes/` (two levels above this package):

```bash
make run                  # buildout, restart ZEO, then bin/instance1 fg
bin/buildout              # Build/install
bin/zeoserver restart     # Run ZEO server that manages ZODB connection
bin/instance1 fg          # Run Plone in foreground (http://localhost:8080, admin:admin)
bin/code-analysis         # flake8 + flake8-isort on src/cedes.core/src
```

Imports follow isort's Plone style: one name per `from` line, `from` imports before plain `import`s, sorted case-insensitively.

## Running tests

```bash
# From the buildout root (buildout.cedes/)
bin/test -s cedes.core                       # All tests
bin/test -s cedes.core -t test_onThemeAdded  # One test (unanchored name)
```

- Modules read `BUILDOUT_DIR` and `INSTANCE_HOME` at import; `bin/test` gets them from `[testenv]` in `buildout.cedes/dev.cfg`.
- `testing.py` defines `CEDES_CORE_INTEGRATION_TESTING`. It loads the dependencies' ZCML explicitly (no z3c.autoinclude in tests) and creates `/plan`, a `PlanClassement` with the criteria of `faceted_conf/plan.xml`.
- Write tests with the `imio-plone:plone-write-tests` skill: one `tests/test_<module>.py` per module, one test method per tested method.
- The test layer stacks a global component registry over the base one, and an adapter registered in the top one wins whatever the specificity of its interfaces. A running instance picks the most specific one: behavior markers come before the class interfaces, so the `plone.textindexer` indexer beat an indexer for `IResource` (now overridden in `overrides.zcml`). When a registration must replace another one, assert the lookup (`getGlobalSiteManager().adapters.lookup(...)`) and check it live with `bin/instance1 run`.

## Branches and buildout.cfg

The buildout lives in its own repository (`goforweb/buildout.cedes`). Checked-out packages and their branches are declared in `buildout.cedes/sources.cfg` and `auto-checkout` in `dev.cfg`.
When a branch depends on a branch of another package (e.g. `eea.facetednavigation`), set `branch=<its branch>` on its line in `sources.cfg` (and add it to `auto-checkout` if needed). Before merging the PR, restore the original branch.

## Changelog

Update `CHANGES.rst` for every user-facing change. Format:

```rst
- Description of change with `backtick-quoted` code references.
  [author_shortname]
```
