# -*- coding: utf-8 -*-

from cedes.core.testing import CEDES_CORE_INTEGRATION_TESTING
from plone import api
from plone.app.testing import login
from plone.app.testing import setRoles
from plone.app.testing import TEST_USER_ID
from zope.component import getMultiAdapter
from zope.event import notify
from zope.traversing.interfaces import BeforeTraverseEvent

import unittest


class TestCeDESUserDataPanel(unittest.TestCase):

    layer = CEDES_CORE_INTEGRATION_TESTING

    def setUp(self):
        self.portal = self.layer['portal']
        self.request = self.layer['request']
        # apply the cedes.core browser layer
        notify(BeforeTraverseEvent(self.portal, self.request))
        setRoles(self.portal, TEST_USER_ID, ['Manager'])
        api.user.create(email='free@example.com', username='free',
                        properties={'member_type': 'CeDES Free'})
        api.user.create(email='full@example.com', username='full',
                        properties={'member_type': 'CeDES 100%'})

    def _render_panel(self):
        view = getMultiAdapter((self.portal, self.request), name='personal-information')
        return view, view()

    def test_updateWidgets(self):
        # a Free member does not see the bill fields
        login(self.portal, 'free')
        view, html = self._render_panel()
        self.assertIn('school_name', view.widgets)
        self.assertNotIn('bill_tva', view.widgets)
        self.assertIn("Coordonnées de l'institution", html)
        self.assertNotIn('Facturation', html)
        # school label is shown before the school fields
        field_names = list(view.fields.keys())
        self.assertEqual(view.contentProviders['school_label'].position,
                         field_names.index('school_name'))
        # a 100% member sees the bill fields
        login(self.portal, 'full')
        view, html = self._render_panel()
        self.assertIn('bill_tva', view.widgets)
        self.assertIn('Facturation', html)


class TestTitleView(unittest.TestCase):

    layer = CEDES_CORE_INTEGRATION_TESTING

    def test___call__(self):
        portal = self.layer['portal']
        request = self.layer['request']
        # apply the cedes.core browser layer
        notify(BeforeTraverseEvent(portal, request))
        setRoles(portal, TEST_USER_ID, ['Manager'])
        # the type image is the first element of the title of resources, structured folders and e-mails
        for portal_type in ('ArticleGratuit', 'ArticlePayant', 'Audio', 'Bibliographie', 'SequenceApprentissage',
                            'SiteInternet', 'Statistiques', 'Video', 'DossierStructure', 'EmailContent'):
            obj = api.content.create(container=portal, type=portal_type, id=portal_type.lower(),
                                     title='Mon ' + portal_type)
            html = getMultiAdapter((obj, request), name='title')()
            self.assertRegex(
                html,
                r'^<h1 class="documentFirstHeading">\s*<img class="image-left"\s+src="[^"]*/\+\+plone\+\+cedes\.core/big-{0}\.gif"'
                .format(portal_type.lower()))
            self.assertRegex(html, r'Mon {0}\s*</h1>'.format(portal_type))
        # the title of a Point is numbered in its structured folder
        point = api.content.create(container=portal['dossierstructure'], type='Point', id='point',
                                   title='Mon Point')
        html = getMultiAdapter((point, request), name='title')()
        self.assertRegex(
            html, r'^<h1 class="documentFirstHeading">\s*<img class="image-left"\s+src="[^"]*/\+\+plone\+\+cedes\.core/big-point\.gif"')
        self.assertRegex(html, r'>\s*1 Mon Point\s*</h1>')
        # a private element is highlighted
        api.content.transition(obj=obj, to_state='private')
        self.assertRegex(getMultiAdapter((obj, request), name='title')(), r'^<h1 class="documentFirstHeading state-private">')
