# -*- coding: utf-8 -*-

from cedes.core.interfaces import IThemeFacetedNavigable
from cedes.core.testing import CEDES_CORE_INTEGRATION_TESTING
from cedes.core.upgrades import upgrade_to_2
from cedes.core.upgrades import upgrade_to_3
from cedes.core.upgrades import upgrade_to_5
from cedes.core.upgrades import upgrade_to_6
from cedes.core.upgrades import upgrade_to_7
from cedes.core.upgrades import upgrade_to_8
from cedes.core.upgrades import upgrade_to_9
from cedes.core.upgrades import upgrade_to_10
from cedes.core.upgrades import upgrade_to_11
from cedes.core.upgrades import upgrade_to_12
from cedes.core.upgrades import upgrade_to_13
from cedes.core.upgrades import upgrade_to_14
from cedes.core.upgrades import upgrade_to_15
from cedes.core.upgrades import upgrade_to_16
from cedes.core.upgrades import upgrade_to_17
from cedes.core.upgrades import upgrade_to_18
from cedes.core.upgrades import upgrade_to_19
from cedes.core.utils import get_intid
from eea.facetednavigation.criteria.interfaces import ICriteria
from eea.facetednavigation.interfaces import IDisableSmartFacets
from eea.facetednavigation.interfaces import IFacetedNavigable
from eea.facetednavigation.layout.interfaces import IFacetedLayout
from plone import api
from plone.app.testing import setRoles
from plone.app.testing import TEST_USER_ID
from plone.app.querystring.interfaces import IQuerystringRegistryReader
from plone.base.interfaces.resources import IBundleRegistry
from plone.portlets.interfaces import IPortletType
from plone.registry.interfaces import IRegistry
from Products.CMFCore.indexing import processQueue
from types import SimpleNamespace
from z3c.relationfield.relation import RelationValue
from zope.annotation.interfaces import IAnnotations
from zope.component import getUtility
from zope.component import queryUtility
from zope.interface import alsoProvides
from zope.interface import directlyProvides
from zope.interface import noLongerProvides

import unittest


class TestUpgrades(unittest.TestCase):

    layer = CEDES_CORE_INTEGRATION_TESTING

    def setUp(self):
        self.portal = self.layer['portal']
        setRoles(self.portal, TEST_USER_ID, ['Manager'])

    def test_upgrade_to_2(self):
        api.user.create(email='imported@example.com', username='imported',
                        properties={'member_type': 'CeDES 100%'})
        api.user.create(email='registered@example.com', username='registered',
                        properties={'member_type': 'CeDES 100%'})
        api.group.create(groupname='group', title='Group')
        storage = self.portal.acl_users.mutable_properties._storage
        # imported members were stored before some memberdata properties existed
        imported_properties = storage['imported']
        del imported_properties['member_type']
        del imported_properties['newsletter']
        storage['imported'] = imported_properties

        upgrade_to_2(self.portal.portal_setup)
        # missing properties get their default value
        self.assertEqual(storage['imported']['member_type'], '')
        self.assertTrue(storage['imported']['newsletter'])
        self.assertEqual(storage['imported']['email'], 'imported@example.com')
        # stored values are kept
        self.assertEqual(storage['registered']['member_type'], 'CeDES 100%')
        # groups do not get member properties
        self.assertNotIn('member_type', storage['group'])

    def test_upgrade_to_3(self):
        plan = self.portal['plan']
        plan_criteria = ICriteria(plan).keys()
        theme = api.content.create(container=plan, type='Theme', id='theme', title='Theme')
        # imported Themes lost their marker interfaces and display layout
        directlyProvides(theme)
        theme.manage_delProperties(['layout'])
        self.assertFalse(IFacetedNavigable.providedBy(theme))
        self.assertNotEqual(theme.getLayout(), 'facetednavigation_view')

        upgrade_to_3(self.portal.portal_setup)
        self.assertTrue(IFacetedNavigable.providedBy(theme))
        self.assertTrue(IThemeFacetedNavigable.providedBy(theme))
        self.assertEqual(theme.getLayout(), 'facetednavigation_view')
        self.assertEqual(IFacetedLayout(theme).layout, 'faceted-theme-view')
        self.assertEqual(ICriteria(theme).keys(), plan_criteria)
        # criteria of the PlanClassement are kept
        self.assertEqual(ICriteria(plan).keys(), plan_criteria)

    def test_upgrade_to_5(self):
        registry = getUtility(IRegistry)
        # bundles of eea.facetednavigation on Plone 5
        for name in ('faceted-jquery', 'faceted-view', 'faceted-edit'):
            registry.registerInterface(IBundleRegistry, prefix='plone.bundles/{0}'.format(name))
            registry['plone.bundles/{0}.jscompilation'.format(name)] = '++plone++static/{0}.min.js'.format(name)

        upgrade_to_5(self.portal.portal_setup)
        for name in ('faceted-jquery', 'faceted-view', 'faceted-edit'):
            self.assertIsNone(registry.get('plone.bundles/{0}.jscompilation'.format(name)))
            self.assertFalse(list(registry.records.keys(
                min='plone.bundles/{0}.'.format(name), max='plone.bundles/{0}.\xff'.format(name))))
        # bundles of eea.facetednavigation 17 are kept
        self.assertEqual(registry['plone.bundles/faceted.jquery.jscompilation'],
                         '++plone++facetednavigation/faceted-jquery.min.js')

    def test_upgrade_to_6(self):
        plan = self.portal['plan']
        theme = api.content.create(container=plan, type='Theme', id='theme', title='Theme')
        # sites installed before had type ids as titles and a checkbox filter
        portal_types = self.portal.portal_types
        portal_types['ArticlePayant'].title = 'ArticlePayant'
        portal_types['Video'].title = 'Video'
        criterion = ICriteria(plan).get('c1')
        criterion.update(widget='checkbox', title='Type de resource')
        del criterion.multiple

        upgrade_to_6(self.portal.portal_setup)
        self.assertEqual(portal_types['ArticlePayant'].title, 'Article payant')
        self.assertEqual(portal_types['Video'].title, 'Vidéo')
        criterion = ICriteria(plan).get('c1')
        self.assertEqual(criterion.get('widget'), 'multiselect')
        self.assertEqual(criterion.get('title'), 'Type de ressource')
        self.assertTrue(criterion.get('multiple'))
        # the Theme displays a multiple select with french labels
        html = theme.restrictedTraverse('facetednavigation_view')()
        self.assertRegex(html, r'id="c1_widget"[^>]*>')
        c1_widget = html[html.index('id="c1_widget"'):]
        c1_widget = c1_widget[:c1_widget.index('</select>')]
        self.assertIn('Type de ressource', c1_widget)
        self.assertRegex(c1_widget, r'<select class="faceted_multiselect form-select"[^>]*multiple')
        self.assertIn('Article payant', c1_widget)
        self.assertIn('Vidéo', c1_widget)

    def test_upgrade_to_7(self):
        plan = self.portal['plan']
        theme = api.content.create(container=plan, type='Theme', id='theme', title='Theme')
        # sites installed before displayed the user id with the "J'aime" title
        criterion = ICriteria(plan).get('c11')
        criterion.update(vocabulary='eea.faceted.vocabularies.CurrentUser')
        del criterion.custom_css

        upgrade_to_7(self.portal.portal_setup)
        criterion = ICriteria(plan).get('c11')
        self.assertEqual(criterion.get('vocabulary'), 'cedes.core.vocabularies.currentuserlikesvocabulary')
        self.assertEqual(criterion.get('custom_css'), 'hide-title')
        # the Theme displays a "J'aime" checkbox, the title is hidden with CSS
        html = theme.restrictedTraverse('facetednavigation_view')()
        c11_widget = html[html.index('id="c11_widget"'):]
        c11_widget = c11_widget[:c11_widget.index('</fieldset>')]
        self.assertRegex(html, r'<div[^>]*class="[^"]*hide-title[^"]*"[^>]*id="c11_widget"'
                               r'|<div[^>]*id="c11_widget"[^>]*class="[^"]*hide-title')
        self.assertRegex(c11_widget, r'<label[^>]*>\s*J\'aime\s*</label>')
        # the user id is the value, it is not displayed
        self.assertNotRegex(c11_widget, r'>\s*test_user_1_\s*<')

    def test_upgrade_to_8(self):
        plan = self.portal['plan']
        # imported PlanClassement used smart facets, filters were hidden as the plan
        # is displayed instead of paginated results
        noLongerProvides(plan, IDisableSmartFacets)
        html = plan.restrictedTraverse('facetednavigation_view')()
        self.assertNotIn('id="faceted-center-column"', html)

        upgrade_to_8(self.portal.portal_setup)
        self.assertTrue(IDisableSmartFacets.providedBy(plan))
        # filters are displayed above the plan
        html = plan.restrictedTraverse('facetednavigation_view')()
        self.assertIn('id="faceted-center-column"', html)
        self.assertIn('Type de ressource', html)

    def test_upgrade_to_9(self):
        plan = self.portal['plan']
        theme = api.content.create(container=plan, type='Theme', id='theme', title='Theme')
        # upgrade_to_7 hid the title of the "J'aime" filter
        ICriteria(plan).get('c11').update(custom_css='hide-title')

        upgrade_to_9(self.portal.portal_setup)
        self.assertEqual(ICriteria(plan).get('c11').get('custom_css'), 'hide-labels')
        # title "J'aime" and a checkbox whose label "J'aime" is hidden with CSS
        html = theme.restrictedTraverse('facetednavigation_view')()
        self.assertRegex(html, r'<div[^>]*class="[^"]*hide-labels[^"]*"[^>]*id="c11_widget"'
                               r'|<div[^>]*id="c11_widget"[^>]*class="[^"]*hide-labels')
        c11_widget = html[html.index('id="c11_widget"'):]
        c11_widget = c11_widget[:c11_widget.index('</fieldset>')]
        self.assertRegex(c11_widget, r'<legend[^>]*>\s*J\'aime\s*</legend>')
        self.assertRegex(c11_widget, r'<label class="form-check-label"[^>]*>\s*J\'aime\s*</label>')

    def test_upgrade_to_10(self):
        registry = getUtility(IRegistry)
        # date indexes were not sortable
        for index in ('cr_date_index', 'cr_first_classification_date_index'):
            prefix = 'plone.app.querystring.field.{0}.'.format(index)
            for key in list(registry.records.keys(min=prefix, max=prefix + '\xff')):
                del registry.records[key]
        self.assertNotIn('cr_date_index', IQuerystringRegistryReader(registry)()['sortable_indexes'])

        upgrade_to_10(self.portal.portal_setup)
        sortable_indexes = IQuerystringRegistryReader(registry)()['sortable_indexes']
        self.assertIn('cr_date_index', sortable_indexes)
        self.assertIn('cr_first_classification_date_index', sortable_indexes)

    def test_upgrade_to_11(self):
        old_behavior = 'collective.dexteritytextindexer.behavior.IDexterityTextIndexer'
        # sites were installed with the collective.dexteritytextindexer behavior
        portal_types = self.portal.portal_types
        for fti in portal_types.objectValues('Dexterity FTI'):
            fti.manage_changeProperties(behaviors=[
                old_behavior if behavior == 'plone.textindexer' else behavior
                for behavior in fti.behaviors])
        theme = api.content.create(container=self.portal['plan'], type='Theme', id='theme',
                                   title='Macroéconomie')
        api.content.create(container=self.portal, type='ArticleGratuit', id='article',
                           title='Mon article', cr_author='Jean Lauteur',
                           cr_classification=[RelationValue(get_intid(theme))])
        catalog = self.portal.portal_catalog
        # searchable fields and associated themes were not in SearchableText
        self.assertFalse(catalog(SearchableText='Lauteur'))
        self.assertFalse(catalog(SearchableText='Macroéconomie', portal_type='ArticleGratuit'))

        upgrade_to_11(self.portal.portal_setup)
        self.assertIn('plone.textindexer', portal_types['ArticleGratuit'].behaviors)
        self.assertNotIn(old_behavior, portal_types['ArticleGratuit'].behaviors)
        self.assertEqual([brain.getId for brain in catalog(SearchableText='Lauteur')], ['article'])
        self.assertEqual(
            [brain.getId for brain in catalog(SearchableText='Macroéconomie', portal_type='ArticleGratuit')],
            ['article'])

    def test_upgrade_to_12(self):
        dossier = api.content.create(container=self.portal, type='DossierStructure',
                                     id='dossier', title='Mon dossier')
        # icons were Plone 4 image URLs or empty: user actions of the toolbar,
        # types of the "Ajouter" menu and their view and edit tabs
        user_actions = self.portal.portal_actions.user
        for action_id, icon_expr in (('plone_setup', 'string:$portal_url/configuration.png'),
                                     ('mon_compte', 'string:$portal_url/account.png'),
                                     ('aide', 'string:$portal_url/help.png'),
                                     ('broken_links', ''),
                                     ('contact', '')):
            user_actions[action_id].manage_changeProperties(icon_expr=icon_expr)
        portal_types = self.portal.portal_types
        for type_id in ('DossierStructure', 'Point'):
            fti = portal_types[type_id]
            fti._updateProperty('icon_expr', 'string:${portal_url}/++plone++cedes.core/point.gif')
            for action in fti.listActions():
                action.setIconExpression('')
        with self.assertLogs('Products.CMFPlone.browser.icons', level='INFO') as logs:
            html = dossier.restrictedTraverse('view')()
        self.assertIn("Icon resolver lookup of 'http:' failed", '\n'.join(logs.output))
        self.assertIn("Icon resolver lookup of '' failed", '\n'.join(logs.output))
        self.assertIn('plone-contentmenu-factories', html)

        upgrade_to_12(self.portal.portal_setup)
        self.assertEqual(user_actions['plone_setup'].icon_expr, 'string:plone-controlpanel')
        self.assertEqual(user_actions['contact'].icon_expr, 'string:plone-contact-info')
        self.assertEqual(portal_types['Point'].icon_expr, 'string:contenttype/point')
        self.assertEqual(portal_types['Point'].getActionObject('object/edit').getIconExpression(),
                         'string:toolbar-action/edit')
        # toolbar actions are memoized on the request, a new request in real life
        del IAnnotations(self.layer['request'])['plone.memoize']
        with self.assertNoLogs('Products.CMFPlone.browser.icons', level='INFO'):
            html = dossier.restrictedTraverse('view')()
        # the "Ajouter" menu displays the image of the Point type
        self.assertIn('++plone++cedes.core/point.gif', html)

    def test_upgrade_to_13(self):
        theme = api.content.create(container=self.portal['plan'], type='Theme', id='theme', title='Theme')
        # upgrade_to_6 named the Bibliographie and Theme types "Ouvrage" and "Subdivision"
        portal_types = self.portal.portal_types
        portal_types['Bibliographie'].title = 'Ouvrage'
        portal_types['Theme'].title = 'Subdivision'

        upgrade_to_13(self.portal.portal_setup)
        self.assertEqual(portal_types['Bibliographie'].title, 'Bibliographie')
        self.assertEqual(portal_types['Theme'].title, 'Thème')
        self.assertEqual(theme.Type(), 'Thème')
        # the "Type de ressource" faceted filter displays "Bibliographie"
        html = theme.restrictedTraverse('facetednavigation_view')()
        c1_widget = html[html.index('id="c1_widget"'):]
        c1_widget = c1_widget[:c1_widget.index('</select>')]
        self.assertRegex(c1_widget, r'<option[^>]*value="Bibliographie"[^>]*>\s*Bibliographie\s*</option>')
        self.assertNotIn('Ouvrage', c1_widget)

    def test_upgrade_to_14(self):
        theme = api.content.create(container=self.portal['plan'], type='Theme', id='theme', title='Theme')
        title = 'Entrepreneurs : tordez le cou aux idées reçues'
        article = api.content.create(container=self.portal, type='ArticleGratuit', id='article',
                                     title=title, cr_classification=[RelationValue(get_intid(theme))])
        # SearchableText was indexed without normalizing the title
        processQueue()
        catalog = self.portal.portal_catalog
        rid = catalog.getrid('/'.join(article.getPhysicalPath()))
        catalog._catalog.getIndex('SearchableText').index_object(rid, SimpleNamespace(SearchableText=title))
        handler = theme.restrictedTraverse('@@faceted_query')
        self.layer['request'].form = {'c3[]': 'entrepreneurs tordez'}
        self.assertEqual(list(handler.query(batch=False)), [])

        upgrade_to_14(self.portal.portal_setup)
        self.assertEqual([brain.getId for brain in handler.query(batch=False)], ['article'])

    def test_upgrade_to_15(self):
        portlet_type = 'cedes.core.portlets.LatestResources'
        # the portlet type did not exist, portlet_recent was a view assigned nowhere
        mapping = self.portal.restrictedTraverse('++contextportlets++plone.rightcolumn')
        del mapping['nouveautes']
        self.portal.getSiteManager().unregisterUtility(provided=IPortletType, name=portlet_type)
        self.assertIsNone(queryUtility(IPortletType, name=portlet_type))

        upgrade_to_15(self.portal.portal_setup)
        self.assertIsNotNone(queryUtility(IPortletType, name=portlet_type))
        self.assertIn('nouveautes', mapping)
        self.assertEqual(mapping['nouveautes'].title, 'Nouveautés')

    def test_upgrade_to_16(self):
        article = api.content.create(container=self.portal, type='ArticleGratuit', id='article', title='Article')
        dossier = api.content.create(container=self.portal, type='DossierStructure', id='dossier', title='Dossier')
        point = api.content.create(container=dossier, type='Point', id='point', title='Point')
        point.cf_resources = [RelationValue(get_intid(article))]
        # imported Points stored None for resources missing at import
        point.__dict__['cf_resources'] = point.__dict__['cf_resources'] + [None]
        point._p_changed = True

        upgrade_to_16(self.portal.portal_setup)
        self.assertEqual([rel.to_object for rel in point.get_cf_resources()], [article])

    def test_upgrade_to_17(self):
        plan = self.portal['plan']
        theme = api.content.create(container=plan, type='Theme', id='theme', title='Theme')
        # sites installed before titled the date range filter "Période (Du/Au)"
        ICriteria(plan).get('c6').update(title='Période (Du/Au)')

        upgrade_to_17(self.portal.portal_setup)
        self.assertEqual(ICriteria(plan).get('c6').get('title'), 'Période')
        # Themes display the criteria of the plan
        html = theme.restrictedTraverse('facetednavigation_view')()
        self.assertRegex(html, r'<legend\s*>\s*Période\s*</legend>')

    def test_upgrade_to_18(self):
        catalog = api.portal.get_tool('portal_catalog')
        # Themes were indexed when their type was titled "Theme"
        fti = self.portal.portal_types['Theme']
        fti.title = 'Theme'
        theme = api.content.create(container=self.portal['plan'], type='Theme', id='theme', title='Theme')
        processQueue()
        fti.title = 'Thème'
        # interfaces were moved or renamed (plone.base, plone.app.dexterity.textindexer...),
        # object_provides only has the former ones
        article = api.content.create(container=self.portal, type='ArticleGratuit', id='article', title='Article')
        processQueue()
        alsoProvides(article, IDisableSmartFacets)

        upgrade_to_18(self.portal.portal_setup)
        processQueue()
        self.assertEqual([brain.Type for brain in catalog(UID=theme.UID())], ['Thème'])
        self.assertEqual([brain.getObject() for brain in catalog(Type='Thème')], [theme])
        self.assertIn(article, [brain.getObject() for brain in
                                catalog(object_provides=IDisableSmartFacets.__identifier__)])

    def test_upgrade_to_19(self):
        wf_tool = api.portal.get_tool('portal_workflow')
        # sites installed before had descriptions saying elements start private
        for wf_id in ('two_states_private_workflow', 'two_states_open_workflow'):
            wf_tool[wf_id].description = '- initial_state is private and element may be published.'

        upgrade_to_19(self.portal.portal_setup)
        for wf_id in ('two_states_private_workflow', 'two_states_open_workflow'):
            self.assertEqual(wf_tool[wf_id].initial_state, 'published')
            self.assertIn('initial_state is published', wf_tool[wf_id].description)
