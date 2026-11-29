# -*- coding: utf-8 -*-
#
# Copyright (c) 2022 by GoForWeb.be
#
# GNU General Public License (GPL)
#

from cedes.core.content.resource import IResource
from cedes.core.interfaces import ICeDESLoveThumbsDontYou
from cedes.core.utils import normalize_data
from cioppino.twothumbs.rate import yays
from plone.app.dexterity.textindexer.behavior import IDexterityTextIndexer
from plone.app.dexterity.textindexer.indexer import dynamic_searchable_text_indexer
from plone.app.dexterity.textindexer.interfaces import IDynamicTextIndexExtender
from plone.indexer import indexer
from zope.annotation import IAnnotations
from zope.component import adapts
from zope.interface import implementer


@indexer(ICeDESLoveThumbsDontYou)
def user_ratings(obj, **kw):
    """Index users that loved a resource."""
    ann = IAnnotations(obj)
    return list(ann.get(yays, {}))


@indexer(IResource)
def has_cr_points(resource):
    """Is resource linked to some Points?"""
    cr_points = resource.cr_points
    # remove 'None' from the cr_points
    return bool([point for point in cr_points if point])


@indexer(IResource)
def associated_theme_uids(resource):
    """
    """
    return resource.get_associated_themes(as_uids=True)


@indexer(IResource)
def all_associated_theme_uids(resource):
    """
    """
    return resource.get_all_associated_themes(as_uids=True)


@indexer(IResource)
def associated_themes_title_and_path(resource):
    """
    """
    return resource.get_associated_themes_title_and_path()


@indexer(IResource)
def cr_date_index(resource):
    """
    """
    return resource.cr_date


@indexer(IResource)
def cr_first_classification_date_index(resource):
    """
    """
    return resource.cr_first_classification_date


@indexer(IResource)
def title_path(resource):
    """
    """
    return resource.get_title_path()


@indexer(IResource)
def colophon_with_author(resource):
    """
    """
    return resource.get_colophon_with_author()


@implementer(IDynamicTextIndexExtender)
class ResourceSearchableTextExtender(object):

    adapts(IResource)

    def __init__(self, context):
        self.context = context

    def __call__(self):
        """Include associated themes title and subjects."""
        res = []
        for theme in self.context.get_associated_themes(as_uids=False):
            res.append(theme.Title())
            res += list(theme.Subject())
        res = ' '.join(res)
        return res


@indexer(IDexterityTextIndexer)
def SearchableText(obj):
    """Replaces the plone.textindexer behavior indexer (overrides.zcml), an indexer
       for IResource is never used: behavior markers come first in what it provides.
       Whole text of resources (title, searchable fields, associated themes) is
       normalized like the faceted search query (normalize_data), so singular and
       plural match."""
    text = dynamic_searchable_text_indexer(obj)()
    if IResource.providedBy(obj):
        text = normalize_data(text)
    return text
