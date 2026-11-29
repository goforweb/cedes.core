# -*- coding: utf-8 -*-

from cedes.core.testing import CEDES_CORE_INTEGRATION_TESTING
from cedes.core.vocabularies import CurrentUserLikesVocabularyFactory
from cedes.core.vocabularies import FacetedSortingVocabularyFactory
from plone.app.querystring.interfaces import IQuerystringRegistryReader
from plone.app.testing import TEST_USER_ID
from plone.registry.interfaces import IRegistry
from zope.component import getUtility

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
