# -*- coding: utf-8 -*-

from cedes.core import logger
from cedes.core.memberdata import CedesMemberData
from DateTime import DateTime
from plone import api
from plone.app.users.browser import membersearch
from plone.app.users.browser.membersearch import IMemberSearchSchema
from plone.app.users.browser.membersearch import MemberSearchForm
from plone.autoform import directives
from plone.memoize.view import memoize
from plone.supermodel import model
from Products.CMFPlone import PloneMessageFactory as _
from Products.Five.browser.pagetemplatefile import ViewPageTemplateFile
from Products.PlonePAS.plugins.property import isStringType
from Products.PlonePAS.plugins.property import ZODBMutablePropertyProvider
from Products.PlonePAS.utils import safe_unicode
from z3c.form import button
from z3c.form.browser.radio import RadioFieldWidget
from z3c.form.widget import SequenceWidget
from z3c.form.widget import StaticWidgetAttribute
from zope import schema
from zope.component import getMultiAdapter


# monkey patch the extractCriteriaFromRequest to manage our usecases
membersearch.__old__extractCriteriaFromRequest = membersearch.extractCriteriaFromRequest


def extractCriteriaFromRequest(criteria):
    """Make most of criteria types work, need to override most of code..."""
    for key in tuple(criteria.keys()):
        if key in ['_authenticator', 'form.buttons.search'] or \
           key.endswith('-empty-marker'):
            del criteria[key]

    for (key, value) in list(criteria.items()):
        # an empty select ("Tous" or empty in links) is no criterion
        if not value or value in ([''], [SequenceWidget.noValueToken]):
            del criteria[key]
        else:
            new_key = key.replace('form.widgets.', '')
            # Bool as a checkbox
            if value == ['selected']:
                value = True
            # Bool as a radio
            if value == 'true':
                value = True
            if value == 'false':
                value = False
            if isinstance(value, (tuple, list)):
                value = value[0]
            criteria[new_key] = value
            del criteria[key]
    # manage dates
    for key in criteria:
        if key.endswith('_time'):
            # search from 2000/01/01 to value
            if key + '_reverse' in criteria:
                criteria[key] = (DateTime('1999/01/01'), DateTime(criteria[key]))
            else:
                # search from value to now
                criteria[key] = (DateTime(criteria[key]), DateTime())
    return criteria


membersearch.extractCriteriaFromRequest = extractCriteriaFromRequest
logger.info("Monkey patching plone.app.users.membersearch (extractCriteriaFromRequest)")


# monkey patch the testMemberData to manage search on DateTime
ZODBMutablePropertyProvider.__old__testMemberData = ZODBMutablePropertyProvider.testMemberData


def testMemberData(self, memberdata, criteria, exact_match=False):
    """Test if a memberdata matches the search criteria.
    """
    from DateTime import DateTime
    for (key, value) in criteria.items():
        testvalue = memberdata.get(key, None)
        if testvalue is None:
            return False

        if isStringType(testvalue):
            testvalue = safe_unicode(testvalue.lower())
        if isStringType(value):
            value = safe_unicode(value.lower())

        if exact_match:
            if value != testvalue:
                return False
        else:
            try:
                # begin changes by cedes.core
                if isinstance(testvalue, DateTime) and isinstance(value, tuple):
                    # if we also have a key that is current key + _negative
                    # then it means we want values not in the values
                    if key + '_negative' in criteria.keys():
                        return testvalue < value[0] or testvalue > value[1]
                    else:
                        return testvalue > value[0] and testvalue < value[1]
                # end changes by cedes.core
                if value not in testvalue:
                    return False
            except TypeError:
                # Fall back to exact match if we can check for
                # sub-component
                if value != testvalue:
                    return False
    return True


ZODBMutablePropertyProvider.testMemberData = testMemberData
logger.info("Monkey patching Products.PlonePAS.plugins.property.ZODBMutablePropertyProvider (testMemberData)")


class ICeDESMemberSearchSchema(IMemberSearchSchema):
    """Provide schema for member search."""

    model.fieldset(
        'extra',
        label=_(u'legend_member_search_criteria',
                default=u'User Search Criteria'),
        fields=['member_type',
                'school_name',
                'school_postal_code',
                'bill_name',
                'last_login_time',
                'last_login_time_negative',
                'has_failed_accounting_f',
                'has_failed_accounting_n',
                'has_bill_waiting_payment',
                'newsletter'])

    # override login for now to change label from u'Name' to u'User Name'
    login = schema.TextLine(
        title=_(u'title_user_name', default=u'User Name'),
        description=_(
            u'help_search_name',
            default=u'Find users whose login name contain'),
        required=False,
    )

    # no member type ("Tous") searches every member
    member_type = schema.Choice(
        title=_(u'title_member_type', default=u'Member type'),
        values=["CeDES Free", "CeDES 100%"],
        required=False)
    school_name = schema.TextLine(
        title=_(u'title_school_name', default=u'School name'),
        required=False)
    school_postal_code = schema.TextLine(
        title=_(u'title_school_postal_code', default=u'School postal code'),
        required=False)
    bill_name = schema.TextLine(
        title=_(u'title_bill_name', default=u'Bill name'),
        required=False)
    last_login_time = schema.Date(
        title=_(u'title_last_login_time', default=u'Last login time'),
        required=False)
    last_login_time_negative = schema.Bool(
        title=_(u'title_last_login_time_negative', default=u'Last login time negative?'),
        description=_(u'descr_last_login_time_negative'),
        required=False)
    has_failed_accounting_f = schema.Bool(
        title=_(u'title_has_failed_accounting_f',
                default=u'Facture échouée'),
        description='Recherche les membres qui ont une facture échouée',
        required=False)
    has_failed_accounting_n = schema.Bool(
        title=_(u'title_has_failed_accounting_n',
                default=u'Note de crédit échouée'),
        description='Recherche les membres qui ont une note de crédit échouée',
        required=False)
    has_bill_waiting_payment = schema.Bool(
        title=_(u'title_has_bill_waiting_payment',
                default=u'Facture en attente de paiement'),
        description='Recherche les membres qui ont une facture en attente de paiement',
        required=False)
    directives.widget('newsletter', RadioFieldWidget)
    newsletter = schema.Bool(
        title=_(u'title_search_newsletter', default=u'Newsletter?'),
        required=False)


MemberTypeNoValueMessage = StaticWidgetAttribute(
    'Tous', field=ICeDESMemberSearchSchema['member_type'])


class CeDESMemberSearchForm(MemberSearchForm):
    """ """

    # disable to ease back to search form results after actions (member credit, ...)
    enableCSRFProtection = False

    # use GET instead POST so we have parameters in URL and it is easier to come back to it
    method = 'get'

    schema = ICeDESMemberSearchSchema
    template = ViewPageTemplateFile('templates/membersearch_form.pt')
    b_size = 30

    @property
    @memoize
    def results(self):
        """Complete shown results with stored member properties and account infos.
           Memoized because plone.app.users searches again each time results is accessed,
           so completed results would be lost before the template uses them."""
        results = super(CeDESMemberSearchForm, self).results
        portal = api.portal.get()
        mutable_properties = portal.acl_users.mutable_properties
        properties_storage = mutable_properties._storage
        default_properties = mutable_properties._getDefaultValues()
        # the login is searched by source_users only, that ignores other criteria
        # (mutable_properties searches them but ignores the login), apply them too
        criteria = membersearch.extractCriteriaFromRequest(self.request.form.copy())
        property_criteria = {key: value for key, value in criteria.items()
                             if key != 'login' and key in ICeDESMemberSearchSchema}
        if 'login' in criteria and property_criteria:
            results = [
                user_info for user_info in results
                if mutable_properties.testMemberData(
                    dict(default_properties, **properties_storage.get(user_info['login'], {})),
                    property_criteria)]
        # only compute values for shown results, as the template Batch uses orphan=1,
        # the last page may show one more result
        b_start = int(self.request.form.get('b_start', 0))
        for user_info in results[b_start:b_start + self.b_size + 1]:
            if user_info['login'] in properties_storage:
                user_info.update(properties_storage.get(user_info['login']))
            # the storage only holds the memberdata properties that existed
            # when the user properties were last written, use defaults for others
            for prop_name, default_value in default_properties.items():
                user_info.setdefault(prop_name, default_value)
            # find max login time
            user_info['login_time'] = max([
                user_info['login_time'],
                user_info['last_login_time'],
                user_info['first_login_time']])
            # expiration_date and last_payment_date are not stored
            user_info['last_payment_date'] = \
                CedesMemberData.get_last_payment_date(
                    user_info['account_bills'])
            user_info['expiration_date'] = \
                CedesMemberData.get_expiration_date(user_info['last_payment_date'])
            user_info['credit_expiration_warning'] = False
            user_info['credit_expired_warning'] = False
            if user_info['expiration_date']:
                if user_info['expiration_date'] > self.now and \
                   user_info['expiration_date'] - self.now < 30:
                    user_info['credit_expiration_warning'] = True
                if user_info['expiration_date'] <= self.now:
                    user_info['credit_expired_warning'] = True
            # bill waiting payment date
            user_info['payment_expiration_date'] = None
            bill_waiting_payment = CedesMemberData._bill_waiting_payment(user_info['account_bills'])
            user_info['payment_expiration_warning'] = False
            user_info['payment_expired_warning'] = False
            if bill_waiting_payment:
                user_info['payment_expiration_date'] = bill_waiting_payment['date'] + 30
                if user_info['payment_expiration_date'] > self.now and \
                   user_info['payment_expiration_date'] - self.now < 10:
                    user_info['payment_expiration_warning'] = True
                if user_info['payment_expiration_date'] <= self.now:
                    user_info['payment_expired_warning'] = True
        return results

    @button.buttonAndHandler(_(u'title_search', default=u'Search'),
                             name='search')
    def handleApply(self, action):
        """Set values used to complete and display results."""
        super(CeDESMemberSearchForm, self).handleApply(self, action)
        self.now = DateTime()
        ploneview = getMultiAdapter((self.context, self.request), name='plone')
        self.toLocalizedTime = ploneview.toLocalizedTime
