# -*- coding: utf-8 -*-

from cedes.core import logger
from cedes.core.content.resource import IResource
from cedes.core.events import onThemeAdded
from copy import deepcopy
from eea.facetednavigation.criteria.interfaces import ICriteria
from eea.facetednavigation.interfaces import IDisableSmartFacets
from plone import api
from plone.app.upgrade.v60.betas import rename_dexteritytextindexer_behavior
from plone.dexterity.schema import SCHEMA_CACHE
from plone.registry.interfaces import IRegistry
from Products.ZCatalog.ProgressHandler import ZLogHandler
from zope.component import getUtility
from zope.interface import alsoProvides


def upgrade_to_2(context):
    """Imported members were stored before some portal_memberdata properties
       existed, set the default value of every missing property."""
    mutable_properties = api.portal.get().acl_users.mutable_properties
    storage = mutable_properties._storage
    default_properties = mutable_properties._getDefaultValues()
    updated = 0
    for user_id, properties in list(storage.items()):
        if properties.get('isGroup'):
            continue
        missing = {name: deepcopy(value) for name, value in default_properties.items()
                   if name not in properties}
        if missing:
            properties.update(missing)
            # properties is a dict, notify persistence machinery of change
            storage[user_id] = properties
            updated += 1
    logger.info('Added missing memberdata properties to {0} member(s).'.format(updated))


def upgrade_to_3(context):
    """Imported Themes lost the faceted navigation configuration done when a Theme
       is added, apply it again.  PlanClassement is left as is, it holds the criteria
       that onThemeAdded would empty."""
    catalog = api.portal.get_tool('portal_catalog')
    brains = catalog.unrestrictedSearchResults(portal_type='Theme')
    for brain in brains:
        onThemeAdded(brain._unrestrictedGetObject(), None)
    logger.info('Configured faceted navigation of {0} Theme(s).'.format(len(brains)))


def upgrade_to_4(context):
    """Gopress import was replaced by belga.press import, update the action."""
    context.runImportStepFromProfile('profile-cedes.core:default', 'actions')


def upgrade_to_5(context):
    """Remove Plone 5 bundles of former eea.facetednavigation versions, replaced by its
       faceted.* bundles.  'faceted-jquery' is a legacy compilation that fails on Plone 6
       with "define is not defined"."""
    records = getUtility(IRegistry).records
    for name in ('faceted-jquery', 'faceted-view', 'faceted-edit'):
        prefix = 'plone.bundles/{0}.'.format(name)
        for key in list(records.keys(min=prefix, max=prefix + '\xff')):
            del records[key]
    logger.info('Removed Plone 5 eea.facetednavigation bundles.')


def upgrade_to_6(context):
    """Types get back their french title of Products.cedes (type ids were displayed),
       the resource type faceted filter of PlanClassement is a multiselect."""
    type_titles = {
        'ArticleGratuit': 'Article gratuit',
        'ArticlePayant': 'Article payant',
        'Audio': 'Audio',
        'Bibliographie': 'Ouvrage',
        'DossierStructure': 'Dossier structuré',
        'EmailContent': 'Email',
        'PlanClassement': 'Plan de classement',
        'Point': 'Point',
        'SequenceApprentissage': "Séquence d'apprentissage",
        'SiteInternet': 'Site Internet',
        'Statistiques': 'Statistiques',
        'Theme': 'Subdivision',
        'Video': 'Vidéo',
    }
    portal_types = api.portal.get_tool('portal_types')
    for type_id, title in type_titles.items():
        portal_types[type_id].title = title

    catalog = api.portal.get_tool('portal_catalog')
    for brain in catalog.unrestrictedSearchResults(portal_type='PlanClassement'):
        criteria = ICriteria(brain._unrestrictedGetObject())
        for criterion in criteria.values():
            if criterion.get('index') == 'portal_type' and criterion.get('widget') == 'checkbox':
                criterion.update(widget='multiselect', title='Type de ressource', multiple=True)
        # criteria are stored in a PersistentList
        criteria.criteria._p_changed = True
    logger.info('Updated type titles and resource type faceted filter.')


def upgrade_to_7(context):
    """"J'aime" faceted filter of PlanClassement is a checkbox labelled "J'aime" without title."""
    catalog = api.portal.get_tool('portal_catalog')
    for brain in catalog.unrestrictedSearchResults(portal_type='PlanClassement'):
        criteria = ICriteria(brain._unrestrictedGetObject())
        for criterion in criteria.values():
            if criterion.get('index') == 'user_ratings':
                criterion.update(vocabulary='cedes.core.vocabularies.currentuserlikesvocabulary',
                                 custom_css='hide-title')
        # criteria are stored in a PersistentList
        criteria.criteria._p_changed = True
    logger.info('Updated "J\'aime" faceted filter.')


def upgrade_to_8(context):
    """Display faceted filters on PlanClassement so a search may be done from the plan.
       With smart facets (enabled for imported PlanClassement), filters are only displayed
       when results are paginated, the plan is displayed instead of results."""
    catalog = api.portal.get_tool('portal_catalog')
    for brain in catalog.unrestrictedSearchResults(portal_type='PlanClassement'):
        plan = brain._unrestrictedGetObject()
        alsoProvides(plan, IDisableSmartFacets)
        plan.reindexObject(idxs=['object_provides'])
    logger.info('Disabled smart facets on PlanClassement.')


def upgrade_to_9(context):
    """"J'aime" faceted filter displays its title and a checkbox without visible label."""
    catalog = api.portal.get_tool('portal_catalog')
    for brain in catalog.unrestrictedSearchResults(portal_type='PlanClassement'):
        criteria = ICriteria(brain._unrestrictedGetObject())
        for criterion in criteria.values():
            if criterion.get('index') == 'user_ratings':
                criterion.update(custom_css='hide-labels')
        # criteria are stored in a PersistentList
        criteria.criteria._p_changed = True
    logger.info('Updated "J\'aime" faceted filter.')


def upgrade_to_10(context):
    """Date indexes are sortable (querystring registry), the faceted "Tri" filter
       ignored "Date de parution" and "Date d'encodage sur le CeDES".
       EmailContent title "Email" was translated as "Adresse courriel" (plone domain)."""
    context.runImportStepFromProfile('profile-cedes.core:default', 'plone.app.registry')
    api.portal.get_tool('portal_types')['EmailContent'].i18n_domain = 'cedes.core'


def upgrade_to_11(context):
    """collective.dexteritytextindexer behavior is plone.textindexer in Plone 6,
       the behavior was not found: SearchableText ignored searchable fields and
       associated themes, it is reindexed for types that had the behavior."""
    old_behaviors = {
        'collective.dexteritytextindexer',
        'collective.dexteritytextindexer.behavior.IDexterityTextIndexer',
    }
    portal_types = api.portal.get_tool('portal_types')
    ftis = [fti for fti in portal_types.objectValues('Dexterity FTI')
            if old_behaviors.intersection(fti.behaviors)]
    rename_dexteritytextindexer_behavior(context)
    # behaviors are cached until the FTI is committed, needed now to reindex
    for fti in ftis:
        SCHEMA_CACHE.invalidate(fti)
    type_ids = [fti.getId() for fti in ftis]
    catalog = api.portal.get_tool('portal_catalog')
    brains = catalog.unrestrictedSearchResults(portal_type=type_ids)
    for brain in brains:
        brain._unrestrictedGetObject().reindexObject(idxs=['SearchableText'])
    logger.info('Renamed text indexer behavior of %s, reindexed SearchableText of %d elements.',
                ', '.join(type_ids), len(brains))


def upgrade_to_12(context):
    """Icons are names of the Plone 6 icon resolver, Plone 4 image URLs or no icon
       were logged as failed lookups ('http:' or ''): user actions, types (registered
       as plone.icon.contenttype/<type>) and their view and edit actions.
       Like Plone types, FTIs are updated in Python to keep their other properties
       (plone.app.registry import step depends on typeinfo, no dependencies)."""
    context.runImportStepFromProfile('profile-cedes.core:default', 'actions', run_dependencies=False)
    context.runImportStepFromProfile('profile-cedes.core:default', 'plone.app.registry',
                                     run_dependencies=False)
    portal_types = api.portal.get_tool('portal_types')
    for fti in portal_types.objectValues('Dexterity FTI'):
        if not fti.klass.startswith('cedes.core.'):
            continue
        fti._updateProperty('icon_expr', 'string:contenttype/' + fti.getId().lower())
        for action in fti.listActions():
            if action.category == 'object' and action.id in ('view', 'edit'):
                action.setIconExpression('string:toolbar-action/' + action.id)


def upgrade_to_13(context):
    """Type titles "Bibliographie" and "Thème", they were "Ouvrage" and "Subdivision"
       (upgrade_to_6)."""
    portal_types = api.portal.get_tool('portal_types')
    portal_types['Bibliographie'].title = 'Bibliographie'
    portal_types['Theme'].title = 'Thème'


def upgrade_to_14(context):
    """SearchableText of resources is normalized as a whole (normalize_data) like the
       faceted search query, only rich text fields were: words of titles, authors or
       associated themes were not found when their plural was searched."""
    catalog = api.portal.get_tool('portal_catalog')
    brains = catalog.unrestrictedSearchResults(object_provides=IResource.__identifier__)
    for brain in brains:
        brain._unrestrictedGetObject().reindexObject(idxs=['SearchableText'])
    logger.info('Reindexed SearchableText of %d resources.', len(brains))


def upgrade_to_15(context):
    """portlet_recent view is the "Nouveautés" portlet (cedes.core.portlets.LatestResources),
       registered and assigned in the right column of the site, like in Products.cedes."""
    context.runImportStepFromProfile('profile-cedes.core:default', 'portlets', run_dependencies=False)


def upgrade_to_16(context):
    """Imported Points stored None in cf_resources for resources missing at import,
       computing the price of a DossierStructure (@@ds_price), the Point view and
       its edition failed: they are removed (Point.set_cf_resources ignores None)."""
    catalog = api.portal.get_tool('portal_catalog')
    cleaned = 0
    for brain in catalog.unrestrictedSearchResults(portal_type='Point'):
        point = brain._unrestrictedGetObject()
        values = point.get_cf_resources()
        if any(rel is None for rel in values):
            point.cf_resources = values
            cleaned += 1
    logger.info('Removed None resources of %d Points.', cleaned)


def upgrade_to_17(context):
    """The "Période (Du/Au)" faceted filter of PlanClassement is titled "Période"."""
    catalog = api.portal.get_tool('portal_catalog')
    for brain in catalog.unrestrictedSearchResults(portal_type='PlanClassement'):
        criteria = ICriteria(brain._unrestrictedGetObject())
        for criterion in criteria.values():
            if criterion.get('title') == 'Période (Du/Au)':
                criterion.update(title='Période')
        # criteria are stored in a PersistentList
        criteria.criteria._p_changed = True
    logger.info('Renamed "Période (Du/Au)" faceted filter.')


def upgrade_to_18(context):
    """Catalog values left stale by former upgrades: object_provides had interfaces moved or
       renamed since (plone.base, plone.app.discussion, plone.app.dexterity.textindexer),
       Type of Themes was "Theme" (type renamed "Thème" by upgrade step to 13)."""
    catalog = api.portal.get_tool('portal_catalog')
    catalog.reindexIndex('object_provides', None, pghandler=ZLogHandler(1000))
    for brain in catalog.unrestrictedSearchResults(portal_type='Theme'):
        # also updates the Type metadata
        brain._unrestrictedGetObject().reindexObject(idxs=['Type'])
    logger.info('Reindexed object_provides and Type of Themes.')


def upgrade_to_19(context):
    """Workflow descriptions said elements start private, they start published."""
    context.runImportStepFromProfile('profile-cedes.core:default', 'workflow', run_dependencies=False)
