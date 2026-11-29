# -*- coding: utf-8 -*-

from cedes.core.testing import CEDES_CORE_INTEGRATION_TESTING
from DateTime import DateTime
from email import message_from_bytes
from email.header import decode_header
from email.header import make_header
from plone import api
from plone.app.testing import login
from plone.app.testing import logout
from plone.app.testing import setRoles
from plone.app.testing import TEST_USER_ID
from plone.app.testing import TEST_USER_NAME
from plone.app.textfield.value import RichTextValue
from plone.protect.authenticator import createToken
from Products.CMFPlone.tests.utils import MockMailHost
from Products.MailHost.interfaces import IMailHost
from Products.statusmessages.interfaces import IStatusMessage
from urllib.parse import unquote
from zope.component import getMultiAdapter
from zope.event import notify
from zope.traversing.interfaces import BeforeTraverseEvent

import unittest


# what the browser sends, empty text fields included
FREE_DATA = {
    'username': 'jdupont',
    'fullname': 'Jean Dupont',
    'email': 'jean.dupont@example.com',
    'legal_validation': ['selected'],
    'newsletter': ['selected'],
    'school_name': 'Athénée royal',
    'school_email': '',
    'school_address': '',
    'school_postal_code': '',
    'school_locality': '',
    'school_country': ['BE'],
    'school_phone': '',
    'compute': '12',
    'extra_field': '',
}

FULL_DATA = dict(
    FREE_DATA,
    username='mdurant',
    fullname='Marie Durant',
    email='marie.durant@example.com',
    bill_tva='',
    bill_name='Athénée royal',
    bill_email='compta@example.com',
    bill_address='Rue de Fer 1',
    bill_postal_code='5000',
    bill_locality='Namur',
    bill_country=['BE'])


class TestCeDESRegistrationForm(unittest.TestCase):

    layer = CEDES_CORE_INTEGRATION_TESTING

    def setUp(self):
        self.portal = self.layer['portal']
        self.request = self.layer['request']
        # apply the cedes.core browser layer
        notify(BeforeTraverseEvent(self.portal, self.request))
        setRoles(self.portal, TEST_USER_ID, ['Manager'])
        # registration settings of the CeDES site: anonymous may register,
        # the password is chosen with the link received by e-mail
        api.portal.set_registry_record('plone.enable_self_reg', True)
        api.portal.set_registry_record('plone.enable_user_pwd_choice', False)
        api.portal.set_registry_record('plone.email_from_address', 'cedes@example.com')
        api.portal.set_registry_record('plone.email_from_name', 'Administrateur CeDES')
        # the form displays the warning page of the member type
        pages = api.content.create(container=self.portal, type='Folder', id='pages', title='Pages')
        for page_id, text in (('inscription-avertissement-cedesfree', 'Avertissement CeDES Free'),
                              ('inscription-avertissement-cedes100pc', 'Avertissement CeDES 100%')):
            api.content.create(container=pages, type='Document', id=page_id, title=page_id,
                               text=RichTextValue('<p>{0}</p>'.format(text), 'text/html', 'text/x-html-safe'))
        # e-mails are kept instead of being sent, by the MailHost utility (send_mail)
        # and the MailHost of the site (password e-mail of Plone)
        self.mailhost = MockMailHost('MailHost')
        self.addCleanup(setattr, self.portal, 'MailHost', self.portal.MailHost)
        self.portal.MailHost = self.mailhost
        site_manager = self.portal.getSiteManager()
        original_mailhost = site_manager.getUtility(IMailHost)
        site_manager.unregisterUtility(provided=IMailHost)
        site_manager.registerUtility(self.mailhost, provided=IMailHost)
        self.addCleanup(site_manager.registerUtility, original_mailhost, provided=IMailHost)
        self.addCleanup(site_manager.unregisterUtility, provided=IMailHost)
        logout()

    def _form(self, type=None):
        """The @@register form, like an anonymous gets it from the "S'inscrire" links."""
        if type:
            self.request.form['type'] = type
        form = getMultiAdapter((self.portal, self.request), name='register')
        form.update()
        return form

    def _register(self, data, type=None):
        """Submit the registration form like the browser does."""
        self.request.form.clear()
        self.request.form.update({'form.widgets.{0}'.format(name): value for name, value in data.items()})
        # the hidden member_type is sent with the value it was displayed with
        self.request.form['form.widgets.member_type'] = [type == 'free' and 'CeDES Free' or 'CeDES 100%']
        self.request.form['form.buttons.register'] = 'Register'
        self.request.form['_authenticator'] = createToken()
        self.request['REQUEST_METHOD'] = self.request.method = 'POST'
        self.request.response.setStatus(200)
        if type:
            self.request.form['type'] = type
        form = getMultiAdapter((self.portal, self.request), name='register')
        html = form()
        return form, html

    def _mail_subjects(self):
        return [str(make_header(decode_header(message_from_bytes(message)['Subject'])))
                for message in self.mailhost.messages]

    def test_updateWidgets(self):
        # "S'inscrire gratuitement" links to @@register?type=free, without bill fields
        form = self._form(type='free')
        self.assertEqual(form.widgets['member_type'].value, ['CeDES Free'])
        self.assertEqual(form.widgets['member_type'].mode, 'hidden')
        self.assertEqual(form.label, "Formulaire d'inscription - CeDES Free")
        self.assertFalse([name for name in form.widgets if name.startswith('bill')])
        self.assertIn('<p>Avertissement CeDES Free</p>', [msg.message for msg in IStatusMessage(self.request).show()])
        # otherwise the member is a CeDES 100% member, that fills bill fields
        self.request.form.clear()
        form = self._form()
        self.assertEqual(form.widgets['member_type'].value, ['CeDES 100%'])
        self.assertEqual(form.label, "Formulaire d'inscription - CeDES 100%")
        self.assertIn('bill_name', form.widgets)
        self.assertIn('<p>Avertissement CeDES 100%</p>', [msg.message for msg in IStatusMessage(self.request).show()])

    def test_render(self):
        # a member edited its profile since the instance started, the generated schemas of
        # plone.app.users all have the same name, registering the second one hid the fields
        # of ICeDESCombinedRegisterSchema (ComponentLookupError when registering)
        login(self.portal, TEST_USER_NAME)
        getMultiAdapter((self.portal, self.request), name='personal-information')()
        logout()
        self.request.form.clear()
        # a CeDES Free member registers and is sent to the page explaining what follows
        self._register(FREE_DATA, type='free')
        self.assertEqual(unquote(self.request.response.getHeader('location')),
                         self.portal.absolute_url() + '/@@registered?member_type=CeDES Free')
        member = api.user.get(username='jdupont')
        self.assertEqual(member.get_member_type(), 'CeDES Free')
        self.assertEqual(member.getProperty('email'), 'jean.dupont@example.com')
        self.assertEqual(member.getProperty('school_name'), 'Athénée royal')
        self.assertEqual(member.get_registration_date().year(), DateTime().year())
        # managers are told, the member receives the link to choose its password, nothing is billed
        self.assertEqual(len(self.mailhost.messages), 2)
        self.assertIn('[CeDES] - Nouvelle inscription', self._mail_subjects())
        self.assertFalse(member.getProperty('has_failed_accounting_f'))

        # a CeDES 100% member registers with its bill data, credits are billed
        self.mailhost.reset()
        self._register(FULL_DATA)
        self.assertEqual(unquote(self.request.response.getHeader('location')),
                         self.portal.absolute_url() + '/@@registered?member_type=CeDES 100%')
        member = api.user.get(username='mdurant')
        self.assertEqual(member.get_member_type(), 'CeDES 100%')
        self.assertEqual(member.getProperty('bill_name'), 'Athénée royal')
        self.assertEqual(member.getProperty('bill_locality'), 'Namur')
        # accounting is stubbed: the bill is recorded as failed and managers are told
        self.assertTrue(member.getProperty('has_failed_accounting_f'))
        subjects = self._mail_subjects()
        self.assertIn('[CeDES] - Nouvelle inscription', subjects)
        self.assertIn("[CeDES] - Erreur de l'application comptable", subjects)

        # an e-mail address may only be used once, robots are refused
        for username, data, error in (
                ('jdupont2', dict(FREE_DATA, username='jdupont2'),
                 'Un compte est déjà lié à l\'adresse e-mail "jean.dupont@example.com".'),
                ('robot1', dict(FREE_DATA, username='robot1', email='r1@example.com', compute='11'),
                 'Veuillez corriger.'),
                ('robot2', dict(FREE_DATA, username='robot2', email='r2@example.com',
                                extra_field='http://spam.example.com'),
                 'Veuillez corriger.')):
            form, html = self._register(data, type='free')
            messages = [widget_error.message for widget_error in form.widgets.errors]
            self.assertTrue([message for message in messages if message.startswith(error)], messages)
            self.assertIsNone(api.user.get(username=username))

        # a logged in member may not register
        login(self.portal, 'jdupont')
        self.assertRaises(ValueError, self._register, FREE_DATA, type='free')
