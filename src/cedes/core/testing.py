# -*- coding: utf-8 -*-

from plone import api
from plone.app.testing import applyProfile
from plone.app.testing import FunctionalTesting
from plone.app.testing import IntegrationTesting
from plone.app.testing import PLONE_FIXTURE
from plone.app.testing import PloneSandboxLayer

import cedes.core
import cioppino.twothumbs
import eea.facetednavigation
import ftw.referencewidget
import ftw.slider
import os


class CedesCoreLayer(PloneSandboxLayer):

    defaultBases = (PLONE_FIXTURE, )

    def setUpZope(self, app, configurationContext):
        # in the instance, dependencies are loaded by z3c.autoinclude
        for package in (eea.facetednavigation, cioppino.twothumbs, ftw.referencewidget,
                        ftw.slider, cedes.core):
            self.loadZCML(package=package)
        self.loadZCML(package=cedes.core, name='overrides.zcml')

    def setUpPloneSite(self, portal):
        # plone.app.contenttypes.testing needs plone.app.robotframework
        applyProfile(portal, 'plone.app.contenttypes:default')
        applyProfile(portal, 'cedes.core:default')

        # classification plan, its faceted criteria are used by every Theme
        with api.env.adopt_roles(['Manager']):
            plan = api.content.create(
                container=portal, type='PlanClassement', id='plan', title='Plan')
        plan_xml_path = os.path.join(os.path.dirname(__file__), 'faceted_conf', 'plan.xml')
        with open(plan_xml_path, 'rb') as plan_xml:
            plan.unrestrictedTraverse('@@faceted_exportimport').import_xml(
                import_file=plan_xml.read())


CEDES_CORE_FIXTURE = CedesCoreLayer()
CEDES_CORE_INTEGRATION_TESTING = IntegrationTesting(
    bases=(CEDES_CORE_FIXTURE, ), name='CedesCoreLayer:IntegrationTesting')
# tests may commit, needed for example to have blobs on the file system (streamed)
CEDES_CORE_FUNCTIONAL_TESTING = FunctionalTesting(
    bases=(CEDES_CORE_FIXTURE, ), name='CedesCoreLayer:FunctionalTesting')
