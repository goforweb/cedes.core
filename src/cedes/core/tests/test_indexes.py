# -*- coding: utf-8 -*-

from cedes.core.indexes import SearchableText
from cedes.core.testing import CEDES_CORE_INTEGRATION_TESTING
from cedes.core.utils import get_intid
from plone import api
from plone.app.testing import setRoles
from plone.app.dexterity.textindexer.behavior import IDexterityTextIndexer
from plone.app.testing import TEST_USER_ID
from plone.indexer.interfaces import IIndexer
from Products.ZCatalog.interfaces import IZCatalog
from z3c.relationfield.relation import RelationValue
from zope.component import getGlobalSiteManager

import unittest


class TestIndexes(unittest.TestCase):

    layer = CEDES_CORE_INTEGRATION_TESTING

    def setUp(self):
        self.portal = self.layer['portal']
        self.request = self.layer['request']
        setRoles(self.portal, TEST_USER_ID, ['Manager'])

    def test_SearchableText(self):
        # behavior markers come before IResource in what a resource provides, an
        # indexer for IResource is never used, it replaces the plone.textindexer one
        # (the test layer looks up its own registrations first, whatever they are for)
        self.assertIs(
            getGlobalSiteManager().adapters.lookup(
                (IDexterityTextIndexer, IZCatalog), IIndexer, name='SearchableText'),
            SearchableText)
        theme = api.content.create(container=self.portal['plan'], type='Theme', id='theme',
                                   title='Création d\'entreprises')
        api.content.create(container=self.portal, type='ArticlePayant', id='article',
                           title='Entrepreneurs : tordez le cou aux idées reçues',
                           cr_author='Jean Lauteurs',
                           cr_classification=[RelationValue(get_intid(theme))])
        # the faceted search normalizes the searched text (accents, case, plural),
        # the whole indexed text too: title, searchable fields and associated themes
        handler = theme.restrictedTraverse('@@faceted_query')
        for text in ('entrepreneurs tordez', 'entrepreneur tordez', 'Entrepreneurs idée',
                     'lauteur entreprise', 'creation entreprise'):
            self.request.form = {'c3[]': text}
            self.assertEqual([brain.getId for brain in handler.query(batch=False)], ['article'], text)
