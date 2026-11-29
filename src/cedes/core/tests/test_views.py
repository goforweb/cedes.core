# -*- coding: utf-8 -*-

from AccessControl import Unauthorized
from cedes.core.testing import CEDES_CORE_INTEGRATION_TESTING
from datetime import date
from plone import api
from plone.app.testing import login
from plone.app.testing import logout
from plone.app.testing import setRoles
from plone.app.testing import TEST_USER_ID
from zope.component import getMultiAdapter
from zope.event import notify
from zope.traversing.interfaces import BeforeTraverseEvent

import unittest


def _create_classified_articles(portal, count):
    """Articles classified on consecutive days, and one never classified."""
    for day in range(1, count + 1):
        api.content.create(container=portal, type='ArticleGratuit', id='article-{0}'.format(day),
                           title='Article {0}'.format(day), cr_first_classification_date=date(2026, 1, day))
    api.content.create(container=portal, type='ArticleGratuit', id='unclassified', title='Article non classé')


class TestRecentlyModifiedView(unittest.TestCase):

    layer = CEDES_CORE_INTEGRATION_TESTING

    def test___call__(self):
        portal = self.layer['portal']
        request = self.layer['request']
        setRoles(portal, TEST_USER_ID, ['Manager'])
        api.user.create(email='full@example.com', username='full', properties={'member_type': 'CeDES 100%'})
        _create_classified_articles(portal, 22)
        logout()
        # cedes.core browser layer and URL of the "Toutes les nouveautés" link
        notify(BeforeTraverseEvent(portal, request))
        request['URL'] = portal.absolute_url() + '/recently_modified'
        view = getMultiAdapter((portal, request), name='recently_modified')
        # members only
        self.assertRaises(Unauthorized, view)
        login(portal, 'full')
        html = view()
        self.assertRegex(html, r'<h1 class="documentFirstHeading">\s*Nouveautés\s*</h1>')
        # the 20 latest classified resources, like in Products.cedes
        self.assertRegex(html, r'>\s*Article 22\s*<')
        self.assertRegex(html, r'>\s*Article 3\s*<')
        self.assertNotRegex(html, r'>\s*Article 2\s*<')
        self.assertNotIn('Article non classé', html)


class TestCommonResultListingView(unittest.TestCase):

    layer = CEDES_CORE_INTEGRATION_TESTING

    def test_performSearch(self):
        portal = self.layer['portal']
        request = self.layer['request']
        setRoles(portal, TEST_USER_ID, ['Manager'])
        _create_classified_articles(portal, 3)
        # recently_modified: latest classified resources first
        request['URL'] = portal.absolute_url() + '/recently_modified'
        view = getMultiAdapter((portal, request), name='common-result-listing')
        self.assertEqual([brain.getId for brain in view.performSearch()],
                         ['article-3', 'article-2', 'article-1'])

    def test___call__(self):
        portal = self.layer['portal']
        request = self.layer['request']
        setRoles(portal, TEST_USER_ID, ['Manager'])
        for portal_type in ('ArticleGratuit', 'ArticlePayant'):
            api.content.create(container=portal, type=portal_type, id=portal_type.lower(),
                               title='Mon ' + portal_type, cr_author='Auteur ' + portal_type,
                               cr_first_classification_date=date(2026, 1, 1))
        request['URL'] = portal.absolute_url() + '/recently_modified'
        html = getMultiAdapter((portal, request), name='common-result-listing-content')()
        # articles are opened with their view and show their author and colophon
        for portal_type in ('ArticleGratuit', 'ArticlePayant'):
            self.assertIn('href="{0}/{1}/view"'.format(portal.absolute_url(), portal_type.lower()), html)
            self.assertIn('Auteur {0} &mdash;'.format(portal_type), html)
