# -*- coding: utf-8 -*-

from cedes.core.belgapress.forms import compute_imported_article_id
from cedes.core.testing import CEDES_CORE_INTEGRATION_TESTING
from cedes.core.tests.utils import BelgaPressDataMixin
from plone import api
from plone.app.testing import setRoles
from plone.app.testing import TEST_USER_ID
from zope.component import getMultiAdapter
from zope.event import notify
from zope.traversing.interfaces import BeforeTraverseEvent

import unittest


class TestForms(unittest.TestCase):

    def test_compute_imported_article_id(self):
        self.assertEqual(compute_imported_article_id(['501-f0d_1']), 'f0d_1')
        self.assertEqual(compute_imported_article_id(['501-f0d_1', '501-f0d_2']), 'f0d_1-f0d_2')


class TestBelgaPressImportForm(BelgaPressDataMixin, unittest.TestCase):

    layer = CEDES_CORE_INTEGRATION_TESTING

    def setUp(self):
        self.portal = self.layer['portal']
        self.request = self.layer['request']
        # apply the cedes.core browser layer
        notify(BeforeTraverseEvent(self.portal, self.request))
        setRoles(self.portal, TEST_USER_ID, ['Manager'])
        self.setUpBelgaPressPath()
        self.write_synchronized_articles()
        self.folder = api.content.create(container=self.portal, type='Folder', id='revue', title='Revue')

    def _form(self):
        return getMultiAdapter((self.folder, self.request), name='belgapress_import')

    def test_render(self):
        html = self._form()()
        self.assertIn('Importer un article depuis belga.press', html)
        self.assertIn('Tout re-synchroniser avec belga.press', html)
        self.assertIn('Article un', html)
        self.assertIn('@@download-article-image?folderId=501&amp;articleId=f0d_1', html)
        self.assertIn('<td>2023-03-20</td>', html)

    def test_handle_import(self):
        self.request['REQUEST_METHOD'] = 'POST'
        self.request.form.update({'form.buttons.import': 'Importer',
                                  'form.widgets.article_selection': ['501-f0d_1']})
        self._form()()
        self.assertEqual(self.folder['f0d_1'].title, 'Article un')
        self.assertEqual(self.request.response.getHeader('location'),
                         self.folder.absolute_url() + '/f0d_1/view')
