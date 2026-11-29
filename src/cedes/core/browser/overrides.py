# -*- coding: utf-8 -*-

from cedes.core import logger
from cedes.core.browser.register import BillLabelProvider
from cedes.core.browser.register import SchoolLabelProvider
from cedes.core.content.dossierstructure import IPoint
from cedes.core.utils import get_member
from plone import api
from plone.app.contenttypes.browser.folder import FolderView
from plone.app.users.browser.account import AccountPanelForm
from plone.app.users.browser.userdatapanel import UserDataPanel
from plone.app.z3cform.inline_validation import InlineValidationView
from Products.CMFPlone.browser.contact_info import ContactForm
from Products.Five import BrowserView
from Products.Five.browser.pagetemplatefile import ViewPageTemplateFile
from z3c.form.contentprovider import ContentProviders
from z3c.form.interfaces import IFieldsAndContentProvidersForm
from zope.interface import implementer

import json


class CedesContactForm(ContactForm):
    """ """

    template = ViewPageTemplateFile('templates/contact-info.pt')

    def update(self):
        """ """
        super(CedesContactForm, self).update()
        # make send button primary
        self.actions.get('send').addClass('btn-primary')


class CedesFolderView(FolderView):
    """ """

    def __call__(self):
        """ """
        self.member = api.user.get_current()
        return super(CedesFolderView, self).__call__()

    @property
    def no_items_message(self):
        """Do not display the message 'There is no element in this folder.'"""
        return ''


# monkey patch AccountPanel label, displayed at top of my preferences/password forms

@property
def label(self):
    return self.member.Title()


AccountPanelForm.label = label
logger.info("Monkey patching plone.app.users.account.AccountPanelForm (label)")


@implementer(IFieldsAndContentProvidersForm)
class CeDESUserDataPanel(UserDataPanel):
    """ """
    contentProviders = ContentProviders()
    contentProviders['school_label'] = SchoolLabelProvider
    contentProviders['school_label'].position = 0
    contentProviders['bill_label'] = BillLabelProvider
    contentProviders['bill_label'].position = 0

    def _update(self):
        self.member = get_member(self.request)
        self.is_manager = self.member.is_manager()

    def __call__(self):
        """ """
        self._update()
        return super(CeDESUserDataPanel, self).__call__()

    def _hide_bill_fields(self):
        """Hide if member_type is "Free", and user is not Manager."""
        return not self.is_manager and self.member.get_member_type() == "CeDES Free"

    def updateWidgets(self):
        """Hide "bill" fields to member if it is "CeDES Free"."""

        # move ContentProviders at correct position
        # number of fields may vary depending on fact that user is Manager, ...
        field_names = list(self.fields.keys())
        self.contentProviders['school_label'].position = field_names.index('school_name')
        # + 1 is because we inserted the 'school_label' ContentProvider before
        self.contentProviders['bill_label'].position = field_names.index('bill_tva') + 1

        super(CeDESUserDataPanel, self).updateWidgets()
        if self._hide_bill_fields():
            widget_names = [w for w in self.widgets]
            for widget_name in widget_names:
                if widget_name.startswith('bill'):
                    # ContentProviders are in widgets but not in fields
                    if widget_name in self.fields:
                        del self.fields[widget_name]
                    del self.widgets[widget_name]


class CeDESInlineValidationView(InlineValidationView):
    """Disable the z3cform inline validation."""

    def __call__(self, fname=None, fset=None):
        """ """
        self.request.response.setHeader('Content-Type', 'application/json')
        return json.dumps({'errmsg': ''})


class TitleView(BrowserView):
    """Title of resources, structured folders, their points and e-mails, with the image of their type."""

    def __init__(self, context, request):
        self.context = context
        self.request = request
        self.portal = api.portal.get()
        self.portal_url = self.portal.absolute_url()
        self.review_state = api.content.get_state(obj=context, default=None)

    def title(self):
        """A Point is numbered in its structured folder."""
        if IPoint.providedBy(self.context):
            return self.context.restrictedTraverse('@@html-toc').point_title()
        return self.context.Title()
