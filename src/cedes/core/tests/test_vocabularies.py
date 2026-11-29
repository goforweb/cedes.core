# -*- coding: utf-8 -*-

from cedes.core.content.dossierstructure import IPoint
from cedes.core.content.resource import IResource
from cedes.core.testing import CEDES_CORE_INTEGRATION_TESTING
from cedes.core.vocabularies import CurrentUserLikesVocabularyFactory
from cedes.core.vocabularies import FacetedSortingVocabularyFactory
from plone import api
from plone.app.querystring.interfaces import IQuerystringRegistryReader
from plone.app.testing import setRoles
from plone.app.testing import TEST_USER_ID
from plone.registry.interfaces import IRegistry
from zope.component import getUtility

import json
import unittest


class TestFacetedSortingVocabulary(unittest.TestCase):

    layer = CEDES_CORE_INTEGRATION_TESTING

    def test___call__(self):
        vocabulary = FacetedSortingVocabularyFactory(self.layer['portal'])
        self.assertEqual(
            [term.value for term in vocabulary],
            ['cr_date_index', 'cr_first_classification_date_index', 'positive_ratings'])
        # the faceted sorting widget only keeps sortable indexes of the querystring registry
        sortable_indexes = IQuerystringRegistryReader(getUtility(IRegistry))()['sortable_indexes']
        for term in vocabulary:
            self.assertIn(term.value, sortable_indexes)


class TestCurrentUserLikesVocabulary(unittest.TestCase):

    layer = CEDES_CORE_INTEGRATION_TESTING

    def test___call__(self):
        vocabulary = CurrentUserLikesVocabularyFactory(self.layer['portal'])
        # liked resources are indexed with the user id, displayed as "J'aime"
        self.assertEqual([(term.value, term.title) for term in vocabulary], [(TEST_USER_ID, "J'aime")])


class TestNormalizedCatalogVocabulary(unittest.TestCase):

    layer = CEDES_CORE_INTEGRATION_TESTING

    def test___call__(self):
        portal = self.layer['portal']
        request = self.layer['request']
        setRoles(portal, TEST_USER_ID, ['Manager'])
        dossier = api.content.create(container=portal, type='DossierStructure', id='dossier', title='Dossier')
        point = api.content.create(container=dossier, type='Point', id='point', title='Point')
        article = api.content.create(container=portal, type='ArticleGratuit', id='article',
                                     title='Entrepreneurs : tordez le cou aux idées reçues')
        # like the related items widgets selecting resources: vocabulary of the field,
        # searched text between '*', SearchableText of resources is normalized
        for context, field in ((point, IPoint['cf_resources']), (article, IResource['related_items'])):
            for text in ('*entrepreneurs*', '*entrepreneur tordez*', '*Entrepreneurs idées*'):
                request.form = {
                    'name': field.value_type.vocabularyName,
                    'field': field.__name__,
                    'attributes': json.dumps(['UID']),
                    'query': json.dumps({'criteria': [{
                        'i': 'SearchableText',
                        'o': 'plone.app.querystring.operation.string.contains',
                        'v': text}]})}
                results = json.loads(context.restrictedTraverse('@@getVocabulary')())['results']
                self.assertEqual([result['UID'] for result in results], [article.UID()],
                                 '{0} {1}'.format(field.__name__, text))
