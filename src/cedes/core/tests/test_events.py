# -*- coding: utf-8 -*-

from cedes.core.interfaces import IThemeFacetedNavigable
from cedes.core.testing import CEDES_CORE_INTEGRATION_TESTING
from eea.facetednavigation.criteria.interfaces import ICriteria
from eea.facetednavigation.interfaces import IFacetedNavigable
from eea.facetednavigation.layout.interfaces import IFacetedLayout
from plone import api
from plone.app.testing import setRoles
from plone.app.testing import TEST_USER_ID
from zope.annotation import IAnnotations

import unittest


class TestEvents(unittest.TestCase):

    layer = CEDES_CORE_INTEGRATION_TESTING

    def setUp(self):
        self.portal = self.layer['portal']
        setRoles(self.portal, TEST_USER_ID, ['Manager'])
        self.plan = self.portal['plan']

    def test_onThemeAdded(self):
        theme = api.content.create(container=self.plan, type='Theme', id='theme', title='Theme')
        sub_theme = api.content.create(container=theme, type='Theme', id='sub-theme', title='Sub theme')
        plan_criteria = ICriteria(self.plan).keys()
        self.assertTrue(plan_criteria)
        for obj in (theme, sub_theme):
            self.assertTrue(IFacetedNavigable.providedBy(obj))
            self.assertTrue(IThemeFacetedNavigable.providedBy(obj))
            self.assertEqual(obj.getLayout(), 'facetednavigation_view')
            self.assertEqual(IFacetedLayout(obj).layout, 'faceted-theme-view')
            # own criteria are emptied, criteria of the plan are used
            self.assertEqual(len(IAnnotations(obj)['FacetedCriteria']), 0)
            self.assertEqual(ICriteria(obj).keys(), plan_criteria)
        # faceted navigation is rendered with criteria of the plan
        html = sub_theme.restrictedTraverse('facetednavigation_view')()
        self.assertIn('faceted-form', html)
        self.assertIn('Encodé le', html)
