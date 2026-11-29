# -*- coding: utf-8 -*-

from cedes.core.testing import CEDES_CORE_INTEGRATION_TESTING
from plone import api
from plone.app.testing import logout
from plone.app.testing import setRoles
from plone.app.testing import TEST_USER_ID
from plone.app.textfield.value import RichTextValue
from zope.component import getMultiAdapter
from zope.event import notify
from zope.traversing.interfaces import BeforeTraverseEvent

import unittest


class TestCeDESRegisteredView(unittest.TestCase):

    layer = CEDES_CORE_INTEGRATION_TESTING

    def test___call__(self):
        portal = self.layer['portal']
        request = self.layer['request']
        # apply the cedes.core browser layer
        notify(BeforeTraverseEvent(portal, request))
        setRoles(portal, TEST_USER_ID, ['Manager'])
        pages = api.content.create(container=portal, type='Folder', id='pages', title='Pages')
        for page_id, text in (('inscription-confirmation-cedesfree', 'Bienvenue CeDES Free'),
                              ('inscription-confirmation-cedes100pc', 'Bienvenue CeDES 100%')):
            api.content.create(container=pages, type='Document', id=page_id, title=page_id,
                               text=RichTextValue('<p>{0}</p>'.format(text), 'text/html', 'text/x-html-safe'))
        api.content.transition(obj=pages, to_state='published')
        logout()
        # the registration form redirects a new member to the page of its member type
        view = getMultiAdapter((portal, request), name='registered')
        html = view(member_type='CeDES Free')
        self.assertIn('<p>Bienvenue CeDES Free</p>', html)
        self.assertNotIn('Bienvenue CeDES 100%', html)
        html = view(member_type='CeDES 100%')
        self.assertIn('<p>Bienvenue CeDES 100%</p>', html)
        self.assertNotIn('Bienvenue CeDES Free', html)
