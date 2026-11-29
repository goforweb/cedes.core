# -*- coding: utf-8 -*-

from cedes.core.testing import CEDES_CORE_INTEGRATION_TESTING
from plone import api
from plone.app.testing import login
from plone.app.testing import setRoles
from plone.app.testing import TEST_USER_ID
from zope.component import getMultiAdapter
from zope.event import notify
from zope.traversing.interfaces import BeforeTraverseEvent

import re
import unittest


def _setup_members(portal, request):
    """A CeDES Free member and a CeDES 100% member without credit."""
    # apply the cedes.core browser layer
    notify(BeforeTraverseEvent(portal, request))
    setRoles(portal, TEST_USER_ID, ['Manager'])
    api.user.create(email='free@example.com', username='free', properties={'member_type': 'CeDES Free'})
    api.user.create(email='full@example.com', username='full', properties={'member_type': 'CeDES 100%'})


class TestArticlePayantView(unittest.TestCase):

    layer = CEDES_CORE_INTEGRATION_TESTING

    def test___call__(self):
        portal = self.layer['portal']
        request = self.layer['request']
        _setup_members(portal, request)
        article = api.content.create(container=portal, type='ArticlePayant', id='article', title='Article')
        # a Free member coming from the site is told to change its subscription in "Mon compte"
        login(portal, 'free')
        request['HTTP_REFERER'] = portal.absolute_url()
        html = getMultiAdapter((article, request), name='view')()
        link = re.search(r'Allez dans <a href="([^"]*)">\s*"Mon compte"</a> pour modifier votre abonnement', html)
        self.assertEqual(link.group(1), portal.absolute_url() + '/@@my-account')


class TestSequenceApprentissageView(unittest.TestCase):

    layer = CEDES_CORE_INTEGRATION_TESTING

    def test___call__(self):
        portal = self.layer['portal']
        request = self.layer['request']
        _setup_members(portal, request)
        sequence = api.content.create(container=portal, type='SequenceApprentissage', id='sequence',
                                      title='Séquence')
        # a 100% member without credit is sent to "Mon compte"
        login(portal, 'full')
        html = getMultiAdapter((sequence, request), name='view')()
        link = re.search(r'solde de points créditeur \(voir <a href="([^"]*)">"Mon compte"</a>\)', html)
        self.assertEqual(link.group(1), portal.absolute_url() + '/@@my-account')


class TestEmailContentView(unittest.TestCase):

    layer = CEDES_CORE_INTEGRATION_TESTING

    def test___call__(self):
        portal = self.layer['portal']
        request = self.layer['request']
        _setup_members(portal, request)
        email = api.content.create(container=portal, type='EmailContent', id='email', title='Mon e-mail')
        html = getMultiAdapter((email, request), name='view')()
        # the title is displayed with the image of the type, like resources
        self.assertEqual(len(re.findall(r'<h1[ >]', html)), 1)
        self.assertRegex(html, r'<h1 class="documentFirstHeading">\s*<img class="image-left"\s+'
                               r'src="[^"]*/big-emailcontent\.gif"[^>]*/>\s*Mon e-mail\s*</h1>')
