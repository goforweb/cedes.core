# -*- coding: utf-8 -*-

from cedes.core.testing import CEDES_CORE_INTEGRATION_TESTING
from cedes.core.vocabularies import CurrentUserLikesVocabularyFactory
from plone.app.testing import TEST_USER_ID

import unittest


class TestCurrentUserLikesVocabulary(unittest.TestCase):

    layer = CEDES_CORE_INTEGRATION_TESTING

    def test___call__(self):
        vocabulary = CurrentUserLikesVocabularyFactory(self.layer['portal'])
        # liked resources are indexed with the user id, displayed as "J'aime"
        self.assertEqual([(term.value, term.title) for term in vocabulary], [(TEST_USER_ID, "J'aime")])
