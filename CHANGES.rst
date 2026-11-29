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
- "J'aime" faceted filter only displays its title and a narrow checkbox (it displayed
  the user id), its label "J'aime" is only for screen readers (`custom_css`
  `hide-labels`). Upgrade steps to 7 and 9 update existing sites.
  [gbastien]
- "Tri" faceted filter offers again "Date de parution" and "Date d'encodage sur le
  CeDES": date indexes are sortable (`plone.app.querystring` registry), "Date de
  parution" used `cr_date` instead of the `cr_date_index` index. Upgrade step to 10.
  [gbastien]
- French: fixed spelling (templates, e-mails, messages, countries), translated workflow
  titles and descriptions and English messages, removed unused translations, the
  `Email` type title was translated "Adresse courriel" (upgrade step to 10).
  Space between start and end dates of date range faceted filters.
  [gbastien]
- Fixed `KeyError: (None, 'lang')` when generating the PDF of a `DossierStructure`
  with xhtml2pdf 0.2.29 (it unlinks the html5lib DOM, `xml:lang` and `lang` on the
  `html` element share the same key), removed `xml:lang` from `dossierstructure_pdf.pt`.
  [gbastien]
- Images were missing from generated PDF: xhtml2pdf 0.2.29 does not fetch URLs
  resolving to an internal address, a `link_callback` gets URLs of the site with a
  subrequest and gives them to xhtml2pdf as `data:` URIs. The subrequest writes to a
  `BytesIO`, its default `StringIO` failed on streamed images (blobs).
  [gbastien]
- Numbering of sub points in the PDF of a `DossierStructure` is the one of its table
  of contents (`@@html-toc`), it ignored private points and `start_numbering_at`.
  [gbastien]
- Fixed "Error resolving behavior collective.dexteritytextindexer.behavior.IDexterityTextIndexer":
  the behavior is `plone.textindexer` of `plone.app.dexterity` in Plone 6, it was not
  found so the full text search ignored searchable fields (author, periodical, text,
  comment) and associated themes. Upgrade step to 11 renames the behavior and reindexes
  `SearchableText`.
  [gbastien]
- Fixed "Icon resolver lookup of 'http:' failed" (and of ''): Plone 6 icons are names
  of `@@iconresolver`, not image URLs. User actions use Plone icons (`plone-controlpanel`,
  `plone-user`, `question-circle`, ...), type images are registered as
  `plone.icon.contenttype/<type>` (the "Ajouter" menu displays them, `Theme`,
  `PlanClassement` and `EmailContent` pointed to missing images) and view/edit actions of
  types use `toolbar-action/view` and `toolbar-action/edit`. Upgrade step to 12.
  [gbastien]
- `Bibliographie` and `Theme` types are named "Bibliographie" and "Thème" instead of
  "Ouvrage" and "Subdivision" (e.g. in the "Type de ressource" faceted filter and the
  "Ajouter" menu). Upgrade step to 13.
  [gbastien]
- Fixed faceted search not finding words of titles, authors or associated themes when
  searched in plural (e.g. "entrepreneurs tordez"): like in `Products.cedes`, the whole
  `SearchableText` of resources is normalized with `normalize_data` (accents, case,
  trailing "s" and "x"), as the faceted query is: it replaces the `plone.textindexer`
  behavior indexer (`overrides.zcml`), more specific than `IResource`, the rich text
  converter of resources was never used either. Upgrade step to 14 reindexes
  `SearchableText` of resources.
  [gbastien]
- Related items widgets selecting resources (`Point` resources, resource related
  items) normalize the searched text like the faceted search, the
  `cedes.core.vocabularies.normalizedcatalogvocabulary` vocabulary: searching
  "entrepreneurs" finds again "Entrepreneurs ..." (as `Products.cedes` did).
  Widgets look it up on the site, it is allowed there like `plone.app.vocabularies.Catalog`
  (`AttributeError: No such field: related_items` when editing a resource).
  [gbastien]
- Member search: "Type de membre" is not required, its empty value "Tous" searches
  every member (the browser refused to submit the required empty select). An empty
  member type in links back to the search also finds imported members without one.
  Other criteria (member type, email, ...) are applied to members searched by login:
  `source_users` searches the login only and ignores them.
  [gbastien]
- Fixed a stray quote in the `tal:define` of the bill waiting payment warning of
  `member_account_details.pt`.
  [gbastien]
- Removed an `ipdb` breakpoint left in `Point.set_cf_resources`.
  [gbastien]
- The `portlet_recent` view (assigned nowhere) is the "Nouveautés" portlet
  (`cedes.core.portlets.LatestResources`), registered and assigned in the right column
  of the site by `portlets.xml` like in `Products.cedes`. Its type image is the
  `contenttype-` class (`getIcon` is no image in Plone 6), the paying article warning
  of CeDES 100% members was the CeDES Free one. Upgrade step to 15.
  [gbastien]
- `recently_modified` ("Toutes les nouveautés" of the portlet) lists the 20 latest
  classified resources for members, like in `Products.cedes`, instead of the Plone page
  of modified elements. The `recently_modified` search of `common-result-listing`
  called `getLatestEntries` that no longer exists.
  [gbastien]
- Fixed `AttributeError: 'NoneType' object has no attribute 'to_object'` computing the
  price of a `DossierStructure` (`@@ds_price`): imported Points stored `None` in their
  resources for resources missing at import. `Point.set_cf_resources` does not store
  `None`, resources of a Point ignore `None` and relations to deleted resources.
  Upgrade step to 16 removes them (the Point view and edition failed too).
  [gbastien]
- The title of a `DossierStructure` and of a `Point` (still numbered) shows the
  image of its type, like resources (`@@title` override also registered for
  `IDossierStructure` and `IPoint`), with the `documentFirstHeading` class.
  "Table des matières" is a `h2`.
  [gbastien]
- Fixed changing the e-mail address in `@@personal-information`: every change was
  refused as "déjà utilisée", `check_email_unicity` was not called. It only finds
  the exact address, an address containing it is another one.
  [gbastien]
- Fixed the `ArticlaPayant` typo in `common-result-listing-content.pt`: paying
  articles show their author and colophon in result listings, like free articles.
  [gbastien]
- Smaller faceted filter titles (`1.125rem` instead of the Bootstrap `legend` size),
  so "Type de ressource" and "Période (Du/Au)" fit on one line.
  [gbastien]
- The "Période (Du/Au)" faceted filter is titled "Période" (`faceted_conf/plan.xml`),
  upgrade step to 17 renames it on existing `PlanClassement`.
  [gbastien]
- Fixed `@@member-search` on the last login date: the criteria after the date
  ("Newsletter?", failed accounting...) were ignored, and "Last login time negative?"
  only worked by chance. It is no criterion by itself, the date range is computed
  once: from the date to now, or before the date.
  [gbastien]
- Fixed the "Mon compte" links of the `ArticlePayant` and `SequenceApprentissage`
  views (`@my-account` was not found, the view is `@@my-account`).
  [gbastien]
- Upgrade step to 18 reindexes catalog values left stale by former upgrades:
  `object_provides` (interfaces moved to `plone.base`, `plone.app.discussion` and
  `plone.app.dexterity.textindexer`) and the `Type` of Themes ("Thème").
  [gbastien]
- The title of an `EmailContent` shows the image of its type, like resources.
  [gbastien]
- Fixed the description of `two_states_private_workflow` and `two_states_open_workflow`:
  elements start published, not private. Upgrade step to 19 reimports workflows.
  [gbastien]
- Fixed `@@register`: a "CeDES Free" member could not register (the submitted
  `member_type` is a tuple, the bill fields stayed required), and registering failed
  with `ComponentLookupError` once `@@personal-information` was used since the
  instance started (an adapter is registered for `ICeDESCombinedRegisterSchema`).
  [gbastien]
- Display the faceted filters on the plan root (`PlanClassement`) so a search may be
  done from the plan: imported plan used smart facets that only display filters with
  paginated results. Upgrade step to 8 disables smart facets on `PlanClassement`.
  [gbastien]
- Fixed grouped import of PDF with PyPDF2 3 (`PdfReader`/`PdfWriter`), the merged
  PDF is written once, `cr_date` of imported articles is a `date`.
  [gbastien]
- Added test infrastructure (`testing.py`) and tests for the member search,
  `@@personal-information`, `onThemeAdded`, `ThemeCriteria` and upgrade steps.
  [gbastien]
