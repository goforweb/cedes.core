# -*- coding: utf-8 -*-

from cedes.core.testing import CEDES_CORE_INTEGRATION_TESTING
from cedes.core.utils import get_intid
from plone import api
from plone.app.testing import setRoles
from plone.app.testing import TEST_USER_ID
from z3c.relationfield.relation import RelationValue

import unittest


class TestPoint(unittest.TestCase):

    layer = CEDES_CORE_INTEGRATION_TESTING

    def setUp(self):
        self.portal = self.layer['portal']
        setRoles(self.portal, TEST_USER_ID, ['Manager'])
        self.kept = api.content.create(container=self.portal, type='ArticleGratuit', id='kept', title='Gardé')
        self.deleted = api.content.create(container=self.portal, type='ArticleGratuit', id='deleted',
                                          title='Supprimé')
        dossier = api.content.create(container=self.portal, type='DossierStructure', id='dossier', title='Dossier')
        self.point = api.content.create(container=dossier, type='Point', id='point', title='Point')
        self.sub_point = api.content.create(container=self.point, type='Point', id='sub-point', title='Sous-point')
        self.point.cf_resources = [RelationValue(get_intid(self.kept)), RelationValue(get_intid(self.deleted))]
        # deleting a linked resource breaks its relation (to_object is None)
        api.content.delete(obj=self.deleted, check_linkintegrity=False)

    def _store_none(self, point):
        """Imported Points stored None for resources missing at import."""
        point.__dict__['cf_resources'] = point.__dict__['cf_resources'] + [None]
        point._p_changed = True

    def test_get_cf_resources(self):
        self._store_none(self.point)
        self.assertEqual(len(self.point.get_cf_resources()), 3)
        # None and broken relations are no resources
        self.assertEqual(self.point.get_cf_resources(the_objects=True), [self.kept])

    def test_set_cf_resources(self):
        self._store_none(self.point)
        # the stored None does not prevent changing resources, None is not stored
        self.sub_point.cf_resources = [None, RelationValue(get_intid(self.kept))]
        self.assertEqual(len(self.sub_point.get_cf_resources()), 1)
        self.point.cf_resources = [RelationValue(get_intid(self.kept))]
        self.assertEqual(self.point.get_cf_resources(the_objects=True), [self.kept])

    def test_get_all_resource_uids(self):
        self._store_none(self.point)
        self.sub_point.cf_resources = [RelationValue(get_intid(self.kept))]
        # the price of a DossierStructure counts its resources (@@ds_price failed)
        self.assertEqual(self.point.get_all_resource_uids(), [self.kept.UID(), self.kept.UID()])
        self.assertEqual(self.point.get_dossier_structure().get_price(total=True), 0)
