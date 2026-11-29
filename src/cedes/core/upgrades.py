# -*- coding: utf-8 -*-

from cedes.core import logger
from cedes.core.events import onThemeAdded
from copy import deepcopy
from eea.facetednavigation.criteria.interfaces import ICriteria
from plone import api
from plone.registry.interfaces import IRegistry
from zope.component import getUtility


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
