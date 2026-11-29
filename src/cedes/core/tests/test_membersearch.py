# -*- coding: utf-8 -*-

from cedes.core.testing import CEDES_CORE_INTEGRATION_TESTING
from DateTime import DateTime
from plone import api
from plone.app.testing import setRoles
from plone.app.testing import TEST_USER_ID
from zope.annotation import IAnnotations
from zope.component import getMultiAdapter

import unittest


class TestCeDESMemberSearchForm(unittest.TestCase):

    layer = CEDES_CORE_INTEGRATION_TESTING

    def setUp(self):
        self.portal = self.layer['portal']
        self.request = self.layer['request']
        setRoles(self.portal, TEST_USER_ID, ['Manager'])
        for username in ('free', 'free2', 'free3'):
            api.user.create(email='{0}@example.com'.format(username), username=username,
                            properties={'member_type': 'CeDES Free'})
        api.user.create(email='full@example.com', username='full',
                        properties={'member_type': 'CeDES 100%'})
        api.user.create(email='imported@example.com', username='imported',
                        properties={'fullname': 'Imported member'})
        # imported members were stored before some memberdata properties existed
        storage = self.portal.acl_users.mutable_properties._storage
        imported_properties = storage['imported']
        del imported_properties['member_type']
        storage['imported'] = imported_properties

    def _search(self, b_start=None, **criteria):
        """Submit the search form like the browser does, member_type is a select."""
        # results are memoized on the request
        IAnnotations(self.request).pop('plone.memoize', None)
        self.request.form.clear()
        self.request.form.update(
            {'form.widgets.{0}'.format(name): value for name, value in criteria.items()})
        self.request.form['form.buttons.search'] = 'Rechercher'
        if b_start is not None:
            self.request.form['b_start'] = b_start
        form = getMultiAdapter((self.portal, self.request), name='member-search')
        form.update()
        return form

    def test_results(self):
        # search on member_type
        form = self._search(member_type=['CeDES 100%'])
        self.assertEqual([result['login'] for result in form.results], ['full'])
        # results are completed with stored properties and account infos, only searched once
        form = self._search(member_type=['CeDES Free'])
        results = form.results
        self.assertIs(form.results, results)
        self.assertEqual(sorted(result['login'] for result in results), ['free', 'free2', 'free3'])
        self.assertEqual(results[0]['member_type'], 'CeDES Free')
        self.assertEqual(results[0]['account_balance'], 0)
        self.assertIn('expiration_date', results[0])
        # missing properties of imported members get their default value,
        # a member searched by login is found by source_users, not by mutable_properties
        form = self._search(login='imported')
        self.assertEqual(len(form.results), 1)
        self.assertEqual(form.results[0]['fullname'], 'Imported member')
        self.assertEqual(form.results[0]['member_type'], '')
        # only shown results are completed, b_start is a string in the request,
        # the last page may show one more result (orphan)
        form = self._search(b_start='1', member_type=['CeDES Free'])
        form.b_size = 1
        completed = [result for result in form.results if 'expiration_date' in result]
        self.assertEqual(len(completed), 2)
        self.assertNotIn('expiration_date', form.results[0])
        # source_users ignores other criteria than the login, they are applied too
        form = self._search(login='free', member_type=['CeDES Free'])
        self.assertEqual(sorted(result['login'] for result in form.results), ['free', 'free2', 'free3'])
        form = self._search(login='free', member_type=['CeDES 100%'])
        self.assertEqual(form.results, [])
        form = self._search(login='imported', member_type=['CeDES Free'])
        self.assertEqual(form.results, [])
        form = self._search(login='ful', email='full@')
        self.assertEqual([result['login'] for result in form.results], ['full'])
        form = self._search(login='ful', email='free@')
        self.assertEqual(form.results, [])
        # no member type ("Tous", or empty in links back to the search) finds every
        # member, also imported members without stored member_type
        all_logins = sorted(user.getUserName() for user in api.user.get_users())
        self.assertIn('imported', all_logins)
        for member_type in (['--NOVALUE--'], ['']):
            form = self._search(member_type=member_type)
            self.assertEqual(sorted(result['login'] for result in form.results), all_logins)
        # last login since a date, or not since a date ("negative")
        for username, last_login in (('free', '2026/11/01'), ('free2', '2025/01/01'), ('full', '2026/11/10')):
            api.user.get(username=username).setMemberProperties({'last_login_time': DateTime(last_login)})
        form = self._search(last_login_time='2026-06-01')
        self.assertEqual(sorted(result['login'] for result in form.results), ['free', 'full'])
        form = self._search(last_login_time='2026-06-01', last_login_time_negative=['selected'])
        logins = [result['login'] for result in form.results]
        self.assertIn('free2', logins)
        self.assertNotIn('free', logins)
        self.assertNotIn('full', logins)
        # criteria after the date are applied too
        api.user.get(username='full').setMemberProperties({'newsletter': False})
        form = self._search(last_login_time='2026-06-01', newsletter='false')
        self.assertEqual([result['login'] for result in form.results], ['full'])
        form = self._search(member_type=['CeDES Free'], last_login_time='2026-06-01',
                            last_login_time_negative=['selected'], newsletter='true')
        # free3 never logged in
        self.assertEqual(sorted(result['login'] for result in form.results), ['free2', 'free3'])

    def test_handleApply(self):
        form = self._search(member_type=['CeDES 100%'])
        self.assertTrue(form.submitted)
        html = form.render()
        # member type is displayed without "CeDES"
        self.assertRegex(html, r'>full</span></a>\s*</td>\s*<td> 100%</td>')
        # an imported member without stored member_type is displayed with an empty type
        form = self._search(login='imported')
        self.assertTrue(form.submitted)
        html = form.render()
        self.assertRegex(html, r'>imported</span></a>\s*</td>\s*<td></td>')

    def test_updateWidgets(self):
        # member type is not required, "Tous" (no value) is selected by default
        form = self._search()
        widget = form.groups[0].widgets['member_type']
        self.assertFalse(widget.required)
        self.assertEqual(widget.items[0]['content'], 'Tous')
        self.assertEqual(widget.items[0]['value'], '--NOVALUE--')
        self.assertTrue(widget.items[0]['selected'])
        self.assertEqual([item['value'] for item in widget.items[1:]], ['CeDES Free', 'CeDES 100%'])
