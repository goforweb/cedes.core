# -*- coding: utf-8 -*-

from cedes.core.browser.portlets import LatestResourcesAssignment
from cedes.core.testing import CEDES_CORE_INTEGRATION_TESTING
from datetime import date
from plone import api
from plone.app.testing import login
from plone.app.testing import logout
from plone.app.testing import setRoles
from plone.app.testing import TEST_USER_ID
from plone.portlets.interfaces import IPortletManager
from plone.portlets.interfaces import IPortletRenderer
from plone.portlets.interfaces import IPortletType
from zope.component import getMultiAdapter
from zope.component import getUtility

import unittest


PORTLET_TYPE = 'cedes.core.portlets.LatestResources'


class TestLatestResourcesRenderer(unittest.TestCase):

    layer = CEDES_CORE_INTEGRATION_TESTING

    def setUp(self):
        self.portal = self.layer['portal']
        self.request = self.layer['request']
        setRoles(self.portal, TEST_USER_ID, ['Manager'])
        api.user.create(email='free@example.com', username='free',
                        properties={'member_type': 'CeDES Free'})
        api.user.create(email='full@example.com', username='full',
                        properties={'member_type': 'CeDES 100%'})
        # resources are new once classified, published at creation
        api.content.create(container=self.portal, type='ArticleGratuit', id='older',
                           title='Article ancien', cr_first_classification_date=date(2025, 1, 1))
        api.content.create(container=self.portal, type='ArticlePayant', id='paying',
                           title='Article payant récent', cr_first_classification_date=date(2026, 1, 1))
        api.content.create(container=self.portal, type='ArticleGratuit', id='unclassified',
                           title='Article non classé')
        logout()

    def _renderer(self):
        manager = getUtility(IPortletManager, name='plone.rightcolumn', context=self.portal)
        view = self.portal.restrictedTraverse('@@plone')
        return getMultiAdapter(
            (self.portal, self.request, view, manager, LatestResourcesAssignment()), IPortletRenderer)

    def test_available(self):
        # only for members
        self.assertFalse(self._renderer().available)
        login(self.portal, 'free')
        self.assertTrue(self._renderer().available)

    def test_update(self):
        login(self.portal, 'free')
        renderer = self._renderer()
        renderer.update()
        self.assertTrue(renderer.is_cedes_free)
        login(self.portal, 'full')
        renderer = self._renderer()
        renderer.update()
        self.assertFalse(renderer.is_cedes_free)

    def test_results(self):
        login(self.portal, 'full')
        renderer = self._renderer()
        renderer.update()
        # latest classified resources first
        self.assertEqual([brain.getId for brain in renderer.results()], ['paying', 'older'])
        html = renderer.render()
        self.assertIn('Nouveautés', html)
        # items are a list in the card body, like other portlets (the theme pads them)
        self.assertRegex(html, r'<div class="card-body">\s*<ul>\s*<li class="portletItem">')
        self.assertIn('Article payant récent', html)
        # the type icon comes from the contenttype- class, getIcon is not an image in Plone 6
        self.assertNotIn('<img', html)
        # a CeDES 100% member without credit is warned about the balance
        self.assertIn('class="portalMessage warning"', html)
        self.assertIn('Solde insuffisant', html)
        self.assertNotIn('Vous devez être membre CeDES 100%', html)
        login(self.portal, 'free')
        renderer = self._renderer()
        renderer.update()
        self.assertIn('Vous devez être membre CeDES 100%', renderer.render())

    def test_get_on_click(self):
        login(self.portal, 'free')
        renderer = self._renderer()
        renderer.update()
        brains = {brain.getId: brain for brain in renderer.results()}
        # a member confirms before opening a paying article
        self.assertEqual(renderer.get_on_click(brains['paying'], 'confirm()'), 'confirm()')
        self.assertEqual(renderer.get_on_click(brains['older'], 'confirm()'), '')


class TestLatestResourcesAddForm(unittest.TestCase):

    layer = CEDES_CORE_INTEGRATION_TESTING

    def test_create(self):
        portal = self.layer['portal']
        setRoles(portal, TEST_USER_ID, ['Manager'])
        # the portlet type is registered by the profile, added like in @@manage-portlets
        portlet_type = getUtility(IPortletType, name=PORTLET_TYPE)
        mapping = portal.restrictedTraverse('++contextportlets++plone.leftcolumn')
        for name in list(mapping.keys()):
            del mapping[name]
        mapping.restrictedTraverse('+/' + portlet_type.addview)()
        self.assertEqual(len(mapping), 1)
        assignment = list(mapping.values())[0]
        self.assertIsInstance(assignment, LatestResourcesAssignment)
        self.assertEqual(assignment.title, 'Nouveautés')
