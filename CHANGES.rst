Changelog
=========

0.1 (unreleased)
----------------

- Created package.
  [gbastien]
- Fixed `KeyError: 'member_type'` in `@@member-search`: `plone.app.users`
  searches again each time `MemberSearchForm.results` is accessed, so results
  are now completed in a memoized `results` property instead of in `handleApply`.
  Missing `portal_memberdata` properties use their default value, `b_start` is
  converted to `int` and the last page orphan is completed.
  Removed leftover `ipdb` breakpoints.
  [gbastien]
- Fixed `AttributeError` in `@@personal-information`: z3c.form `fields.keys()`
  is a dict view, convert it to a `list` before using `index`.
  [gbastien]
- Added upgrade step to 2 that sets the default value of every missing
  `portal_memberdata` property on members stored in `mutable_properties`
  (imported members).
  [gbastien]
- Fixed `ThemeCriteria` adapter: `context` was not set when criteria came from
  the RAM cache (managing criteria from a `Theme` failed) and a persistent object
  was cached between requests, it is no longer cached.
  [gbastien]
- Added upgrade step to 3 that configures again the faceted navigation of every
  existing `Theme` (imported Themes lost it), `PlanClassement` is left as is.
  [gbastien]
- Patch `IUserDataSchema` also in `plone.app.users` `schemaeditor` and
  `userdatapanel` modules, so `@@personal-information` uses CeDES fields whatever
  the order modules are imported.
  [gbastien]
- Include `iw.debug` only when it is installed.
  [gbastien]
- Fixed broken icons (`fontello` and `Glyphicons Halflings` fonts are not in Plone 6),
  use Plone bootstrap icons instead: as CSS masks for `::before` icons (parent links,
  plan tab, member tools, sitemap, slider arrows) and with `@@iconresolver` in
  templates (member search, theme, file download, external links of the dossier
  structure table of contents that used a missing `icon-external-link.png`).
  [gbastien]
- Replaced the Gopress import (web service no longer available) by the belga.press
  import ported from `Products.cedes` `belgapress` (Belga SSO token, labels, clippings
  and pages, page images converted to PDF by ghostscript, preview image and
  "Tout re-synchroniser" in `@@belgapress_import`). Data is stored in `var/belgapress`,
  the client secret is read from the `BELGAPRESS_AUTH_CLIENT_SECRET` env var.
  Upgrade step to 4 updates the import action.
  [gbastien]
- Display the content type image of resources in the `h1` of the title.
  [gbastien]
- Fixed "Uncaught ReferenceError: define is not defined": upgrade step to 5 removes
  the Plone 5 `faceted-jquery`, `faceted-view` and `faceted-edit` bundles of former
  `eea.facetednavigation` versions, its `faceted.*` bundles are used.
  [gbastien]
- "Type de ressource" faceted filter (fixed title) is a multiselect, types get back
  their french title of `Products.cedes` (type ids were displayed, e.g. in this filter).
  Upgrade step to 6 updates existing sites.
  [gbastien]
- Faceted filters are displayed on one line on desktop (they share the line and go
  to next line when narrower than 10em) and one under each other on small screens,
  "Plus de filtres" no longer narrows the filters and results. The search button of
  the text filter is a search icon.
  [gbastien]
- "J'aime" faceted filter is a checkbox labelled "J'aime" (it displayed the user id)
  without title (`custom_css` `hide-title`). Upgrade step to 7 updates existing sites.
  [gbastien]
- Fixed grouped import of PDF with PyPDF2 3 (`PdfReader`/`PdfWriter`), the merged
  PDF is written once, `cr_date` of imported articles is a `date`.
  [gbastien]
- Added test infrastructure (`testing.py`) and tests for the member search,
  `@@personal-information`, `onThemeAdded`, `ThemeCriteria` and upgrade steps.
  [gbastien]
