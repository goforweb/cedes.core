# -*- coding: utf-8 -*-

from cedes.core.testing import CEDES_CORE_INTEGRATION_TESTING
from eea.facetednavigation.criteria.interfaces import ICriteria
from plone import api
from plone.app.testing import setRoles
from plone.app.testing import TEST_USER_ID

import unittest


class TestThemeCriteria(unittest.TestCase):

    layer = CEDES_CORE_INTEGRATION_TESTING

    def setUp(self):
        self.portal = self.layer['portal']
        setRoles(self.portal, TEST_USER_ID, ['Manager'])
        self.plan = self.portal['plan']

    def test___init__(self):
        theme = api.content.create(container=self.plan, type='Theme', id='theme', title='Theme')
        sub_theme = api.content.create(container=theme, type='Theme', id='sub-theme', title='Sub theme')
        plan_criteria = ICriteria(self.plan).keys()
        # criteria of the plan are used, also when adapting several times during a request
        for obj in (self.plan, theme, sub_theme, sub_theme):
            criteria = ICriteria(obj)
            self.assertEqual(criteria.context, self.plan)
            self.assertEqual(criteria.keys(), plan_criteria)
        # a criterion added thru a Theme is added to the plan
        cid = criteria.add('checkbox', 'top', index='portal_type', title='Type')
        self.assertIn(cid, ICriteria(self.plan).keys())
        self.assertIn(cid, ICriteria(theme).keys())
