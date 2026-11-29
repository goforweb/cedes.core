# -*- coding: utf-8 -*-
#
# Copyright (c) 2022 by GoForWeb.be
#
# GNU General Public License (GPL)
#

from eea.facetednavigation.criteria.handler import Criteria as eeaCriteria


class ThemeCriteria(eeaCriteria):
    """
      Criteria for Theme, use criteria stored on root (PlanClassement).
    """

    def __init__(self, context):
        """Not cached: criteria is a persistent object and context is used to manage criteria."""
        root = context if context.is_root() else context.get_root_theme()
        super(ThemeCriteria, self).__init__(root)
