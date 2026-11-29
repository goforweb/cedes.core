# -*- coding: utf-8 -*-

from cedes.core.testing import CEDES_CORE_INTEGRATION_TESTING
from DateTime import DateTime
from plone import api
from plone.app.testing import login
from plone.app.testing import setRoles
from plone.app.testing import TEST_USER_ID
from zope.component import getMultiAdapter

import unittest


class TestFacetedThemeView(unittest.TestCase):

    layer = CEDES_CORE_INTEGRATION_TESTING

    def test_may_search(self):
        portal = self.layer['portal']
        request = self.layer['request']
        setRoles(portal, TEST_USER_ID, ['Manager'])
        api.user.create(email='free@example.com', username='free', properties={'member_type': 'CeDES Free'})
        api.user.create(email='full@example.com', username='full', properties={'member_type': 'CeDES 100%'})
        free = api.user.get(username='free')

        def may_search():
            return getMultiAdapter((portal['plan'], request), name='faceted-theme-view').may_search()

        login(portal, 'full')
        self.assertTrue(may_search())
        # a Free member may search during 7 days after its first login,
        # the logged in member properties are read at login
        free.set_first_login_time(DateTime() - 6)
        login(portal, 'free')
        self.assertTrue(may_search())
        free.set_first_login_time(DateTime() - 8)
        login(portal, 'free')
        self.assertFalse(may_search())
