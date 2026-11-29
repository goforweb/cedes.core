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
