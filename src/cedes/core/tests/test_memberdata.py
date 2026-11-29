# -*- coding: utf-8 -*-

from cedes.core.memberdata import check_email_unicity
from cedes.core.memberdata import check_tva_number
from cedes.core.testing import CEDES_CORE_INTEGRATION_TESTING
from DateTime import DateTime
from plone import api
from plone.app.testing import login
from plone.app.testing import setRoles
from plone.app.testing import TEST_USER_ID
from plone.protect.authenticator import createToken
from zope.component import getMultiAdapter
from zope.event import notify
from zope.traversing.interfaces import BeforeTraverseEvent

import unittest


class TestMemberdata(unittest.TestCase):

    layer = CEDES_CORE_INTEGRATION_TESTING

    def test_check_email_unicity(self):
        portal = self.layer['portal']
        setRoles(portal, TEST_USER_ID, ['Manager'])
        api.user.create(email='marie.dupont@example.com', username='marie')
        self.assertTrue(check_email_unicity('marie.dupont@example.com'))
        # case and surrounding spaces do not make another address
        self.assertTrue(check_email_unicity(' Marie.Dupont@Example.com '))
        self.assertFalse(check_email_unicity('jean.dupont@example.com'))
        # an address that is part of a used one is another address
        self.assertFalse(check_email_unicity('e.dupont@example.com'))
        # some domains may be used by several accounts
        api.user.create(email='prof@unamur.be', username='prof')
        self.assertFalse(check_email_unicity('prof@unamur.be'))

    def test_check_tva_number(self):
        # a Belgian number is checked with its check digit
        self.assertTrue(check_tva_number('BE0888923935'))
        self.assertFalse(check_tva_number('BE0888923936'))
        self.assertTrue(check_tva_number('FR12345678901'))
        self.assertFalse(check_tva_number('FR123'))
        # countries without validator are accepted
        self.assertTrue(check_tva_number('CH123'))
        self.assertFalse(check_tva_number('BE08889239350000000'))


class TestCedesMemberData(unittest.TestCase):

    layer = CEDES_CORE_INTEGRATION_TESTING

    def setUp(self):
        portal = self.layer['portal']
        setRoles(portal, TEST_USER_ID, ['Manager'])
        api.user.create(email='full@example.com', username='full', properties={'member_type': 'CeDES 100%'})
        self.member = api.user.get(username='full')

    def test_add_bill(self):
        self.member.add_bill('F-1', price=3000, mode='F', date=DateTime('2026/01/01'))
        self.member.add_bill('N-1', price=-3000, mode='N', date=DateTime('2026/02/01'),
                             payment_date=DateTime('2026/02/02'))
        self.assertEqual(
            self.member.get_account_bills(),
            ({'bill_id': 'F-1', 'price': 3000, 'mode': 'F', 'date': DateTime('2026/01/01'), 'payment_date': None},
             {'bill_id': 'N-1', 'price': -3000, 'mode': 'N', 'date': DateTime('2026/02/01'),
              'payment_date': DateTime('2026/02/02')}))
        self.assertTrue(self.member.getProperty('has_bill_waiting_payment'))

    def test_add_transaction(self):
        self.member.set_account_balance(30)
        # an article is paid once, then it may be viewed
        self.member.add_transaction('article-uid', 1)
        self.member.add_transaction('article-uid', 1)
        self.assertEqual(self.member.get_account_balance(), 29)
        self.assertTrue(self.member.check_viewable('article-uid'))
        # the PDF of a structured folder is paid each time
        self.member.add_transaction('dossier-uid', 3, is_dossier_structure=True)
        self.member.add_transaction('dossier-uid', 3, is_dossier_structure=True)
        self.assertEqual(self.member.get_account_balance(), 23)
        self.assertEqual([(uid, price) for uid, price, date in self.member.get_account_transactions()],
                         [('article-uid', 1), ('dossier-uid', 3), ('dossier-uid', 3)])


class TestICeDESUserDataSchema(unittest.TestCase):

    layer = CEDES_CORE_INTEGRATION_TESTING

    def _save_personal_information(self, portal, request, email):
        """Save the email of the current member in @@personal-information."""
        request.form = {
            '_authenticator': createToken(),
            'form.widgets.email': email,
            'form.widgets.member_type': ['CeDES Free'],
            'form.widgets.legal_validation': ['selected'],
            'form.widgets.school_name': 'École',
            'form.widgets.school_country': ['BE'],
            'form.buttons.save': 'Enregistrer',
        }
        request['REQUEST_METHOD'] = 'POST'
        request.response.setStatus(200)
        view = getMultiAdapter((portal, request), name='personal-information')
        request['PUBLISHED'] = view
        view()
        return view

    def test_validate_data(self):
        portal = self.layer['portal']
        request = self.layer['request']
        # apply the cedes.core browser layer
        notify(BeforeTraverseEvent(portal, request))
        setRoles(portal, TEST_USER_ID, ['Manager'])
        # a Free member does not have bill fields
        api.user.create(email='free@example.com', username='free', properties={'member_type': 'CeDES Free'})
        api.user.create(email='other@example.com', username='other')
        login(portal, 'free')
        # the email of another member may not be reused
        view = self._save_personal_information(portal, request, 'other@example.com')
        self.assertEqual([error.message for error in view.widgets.errors],
                         ['L\'adresse e-mail "other@example.com" est déjà utilisée.'])
        self.assertEqual(api.user.get(username='free').getProperty('email'), 'free@example.com')
        # keeping its own email or using a new one is possible
        view = self._save_personal_information(portal, request, 'free@example.com')
        self.assertEqual(view.widgets.errors, ())
        view = self._save_personal_information(portal, request, 'new@example.com')
        self.assertEqual(view.widgets.errors, ())
        self.assertEqual(api.user.get(username='free').getProperty('email'), 'new@example.com')
