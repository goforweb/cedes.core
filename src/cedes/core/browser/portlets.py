# -*- coding: utf-8 -*-

from cedes.core import utils
from plone import api
from plone.app.portlets.portlets import base
from plone.app.portlets.portlets.navigation import Renderer as NavigationRenderer
from plone.app.portlets.portlets.recent import Renderer as RecentRenderer
from plone.memoize.instance import memoize
from plone.portlets.interfaces import IPortletDataProvider
from Products.CMFCore.utils import _checkPermission
from Products.Five import BrowserView
from Products.Five.browser.pagetemplatefile import ViewPageTemplateFile
from zope.interface import implementer


class ILatestResourcesPortlet(IPortletDataProvider):
    """Nouveautés: latest resources classified in the plan, for members."""


@implementer(ILatestResourcesPortlet)
class LatestResourcesAssignment(base.Assignment):
    """ """

    @property
    def title(self):
        return 'Nouveautés'


class LatestResourcesRenderer(base.Renderer):
    """ """

    render = ViewPageTemplateFile('templates/portlet_latest_resources.pt')

    @property
    def available(self):
        return not api.user.is_anonymous() and _checkPermission('View', api.portal.get().plan)

    def update(self):
        self.portal_url = api.portal.get().absolute_url()
        self.is_anon = api.user.is_anonymous()
        self.member = api.portal.get_tool('portal_membership').getAuthenticatedMember()
        self.is_cedes_free = not self.is_anon and self.member.is_cedes_free()

    @memoize
    def results(self):
        return utils.get_latest_entries(sort_limit=8)

    def get_on_click(self, brain, onclick_action):
        """Members confirm before opening a paying resource."""
        onclick = ''
        if (brain.portal_type == 'ArticlePayant' and not self.is_anon) or \
           (brain.portal_type == 'SequenceApprentissage' and not self.is_anon and self.is_cedes_free):
            onclick = onclick_action
        return onclick


class LatestResourcesAddForm(base.NullAddForm):
    """ """

    def create(self):
        return LatestResourcesAssignment()


class PortletPlan(BrowserView):
    """ """

    def available(self):
        """ """
        return not self.portal.portal_membership.isAnonymousUser() and \
            _checkPermission("View", self.portal.plan)

    def _update(self):
        """ """
        self.portal = api.portal.get()
        self.portal_url = self.portal.absolute_url()

    def __call__(self):
        """ """
        self._update()
        return super(PortletPlan, self).__call__()


class BasePortletFolders(BrowserView):
    """A portlet that displays published folders of a specific folder at root of Plone."""

    # to be overrided
    main_folder_id = None

    def _update(self):
        """ """
        self.portal = api.portal.get()
        self.portal_url = self.portal.absolute_url()

    def __call__(self):
        """ """
        self._update()
        return super(BasePortletFolders, self).__call__()

    def available(self):
        """ """
        return not self.portal.portal_membership.isAnonymousUser() and \
            _checkPermission("View", self.portal.get(self.main_folder_id))

    def main_folder_title(self):
        """ """
        return self.portal.get(self.main_folder_id).Title()

    def get_folders(self):
        """ """
        catalog = api.portal.get_tool('portal_catalog')
        portal_path = "/".join(self.portal.getPhysicalPath())
        brains = catalog(
            portal_type='Folder',
            path={'query': portal_path + '/' + self.main_folder_id, 'depth': 1},
            sort_on='getObjPositionInParent')
        return brains


class PortletDossiers(BasePortletFolders):
    """ """

    main_folder_id = "dossiers-structures"


class PortletCedes(BasePortletFolders):
    """ """

    main_folder_id = "boite-a-outils"


def _show_portlet(request):
    """ """
    res = True
    if "@@" in request.getURL():
        res = False
    else:
        member = api.user.get_current()
        if member.has_role('Anonymous') or not member.is_manager():
            res = False
    return res


class CedesNavigationRenderer(NavigationRenderer):
    """ """

    @property
    def available(self):
        if not _show_portlet(self.request):
            return False
        return super(CedesNavigationRenderer, self).available


class CedesRecentRenderer(RecentRenderer):
    """ """

    @property
    def available(self):
        if not _show_portlet(self.request):
            return False
        return super(CedesRecentRenderer, self).available
