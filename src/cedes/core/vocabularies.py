# -*- coding: utf-8 -*-
#
# Copyright (c) 2022 by GoForWeb.be
#
# GNU General Public License (GPL)
#

from cedes.core.config import CEDES_RESOURCE_TYPES
from cedes.core.config import COUNTRIES
from cedes.core.utils import normalize_searched_text
from plone import api
from plone.app.content.browser.vocabulary import PERMISSIONS
from plone.app.querystring.vocabularies import CatalogVocabularyFactory
from plone.app.vocabularies.principals import GroupsFactory
from plone.app.vocabularies.principals import PrincipalsFactory
from plone.app.vocabularies.principals import UsersFactory
from plone.memoize import ram
from Products.CMFCore.utils import getToolByName
from zope.interface import implementer
from zope.schema.interfaces import IVocabularyFactory
from zope.schema.vocabulary import SimpleTerm
from zope.schema.vocabulary import SimpleVocabulary


@implementer(IVocabularyFactory)
class SearchableTypesVocabulary(object):
    """ """

    def __call__(self, context):
        res = []
        portal_types = getToolByName(context, 'portal_types')
        for portal_type_name in CEDES_RESOURCE_TYPES:
            type_info = portal_types.get(portal_type_name)
            if type_info:
                res.append(
                    SimpleTerm(type_info.id, type_info.id, type_info.title))
        return SimpleVocabulary(res)


SearchableTypesVocabularyFactory = SearchableTypesVocabulary()


@implementer(IVocabularyFactory)
class CurrentUserLikesVocabulary(object):
    """Current user labelled "J'aime" for the faceted filter on resources the user likes
       (user_ratings index), eea.faceted.vocabularies.CurrentUser displays the user id."""

    def __call__(self, context):
        user_id = api.user.get_current().getId()
        return SimpleVocabulary([SimpleTerm(user_id, user_id, "J'aime")])


CurrentUserLikesVocabularyFactory = CurrentUserLikesVocabulary()


@implementer(IVocabularyFactory)
class FacetedSortingVocabulary(object):
    """ """

    def __call__(self, context):
        res = []
        # values are sortable indexes (registry plone.app.querystring.field.*.sortable),
        # the faceted sorting widget ignores the others
        res.append(SimpleTerm('cr_date_index',
                              'cr_date_index',
                              u'Date de parution (pour les articles)'))
        res.append(SimpleTerm('cr_first_classification_date_index',
                              'cr_first_classification_date_index',
                              u'Date d\'encodage sur le CeDES (toutes ressources)'))
        res.append(SimpleTerm('positive_ratings', 'positive_ratings', u'Les plus aimées'))
        return SimpleVocabulary(res)


FacetedSortingVocabularyFactory = FacetedSortingVocabulary()


@implementer(IVocabularyFactory)
class CountriesVocabulary(object):
    """ """

    def __call__(self, context):
        res = []
        for country_code, country_name in COUNTRIES:
            res.append(SimpleTerm(country_code,
                                  country_code,
                                  country_name))
        return SimpleVocabulary(res)


CountriesVocabularyFactory = CountriesVocabulary()


@implementer(IVocabularyFactory)
class NormalizedCatalogVocabulary(CatalogVocabularyFactory):
    """plone.app.vocabularies.Catalog whose searched text is normalized like the
       SearchableText of resources, for related items widgets selecting resources
       (singular and plural match, like the faceted search)."""

    def __call__(self, context, query=None):
        vocabulary = super(NormalizedCatalogVocabulary, self).__call__(context, query=query)
        searchable_text = vocabulary.query.get('SearchableText')
        if searchable_text:
            searchable_text['query'] = normalize_searched_text(searchable_text['query'])
        return vocabulary


NormalizedCatalogVocabularyFactory = NormalizedCatalogVocabulary()
# related items widgets look their vocabulary up on the site, where only vocabularies
# of PERMISSIONS may be used (else the field is checked on the site and not found)
PERMISSIONS['cedes.core.vocabularies.normalizedcatalogvocabulary'] = \
    PERMISSIONS['plone.app.vocabularies.Catalog']


# override principals/users/groups vocabularies to add caching
class CeDESPrincipalsFactory(PrincipalsFactory):

    def __call___cachekey(method, self, context, query=''):
        '''cachekey method for self.__call__.'''
        return query

    @ram.cache(__call___cachekey)
    def CeDESPrincipalsFactory__call__(self, context, query=''):
        return super(CeDESPrincipalsFactory, self).__call__(context, query)

    # do ram.cache have a different key name
    __call__ = CeDESPrincipalsFactory__call__


class CeDESUsersFactory(UsersFactory):

    def __call___cachekey(method, self, context, query=''):
        '''cachekey method for self.__call__.'''
        return query

    @ram.cache(__call___cachekey)
    def CeDESUsersFactory__call__(self, context, query=''):
        return super(CeDESUsersFactory, self).__call__(context, query)

    # do ram.cache have a different key name
    __call__ = CeDESUsersFactory__call__


class CeDESGroupsFactory(GroupsFactory):

    def __call___cachekey(method, self, context, query=''):
        '''cachekey method for self.__call__.'''
        return query

    @ram.cache(__call___cachekey)
    def CeDESGroupsFactory__call__(self, context, query=''):
        return super(CeDESGroupsFactory, self).__call__(context, query)

    # do ram.cache have a different key name
    __call__ = CeDESGroupsFactory__call__
