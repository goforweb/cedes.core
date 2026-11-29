# -*- coding: utf-8 -*-

from cedes.core import logger
from copy import deepcopy
from plone import api


def upgrade_to_2(context):
    """Imported members were stored before some portal_memberdata properties
       existed, set the default value of every missing property."""
    mutable_properties = api.portal.get().acl_users.mutable_properties
    storage = mutable_properties._storage
    default_properties = mutable_properties._getDefaultValues()
    updated = 0
    for user_id, properties in list(storage.items()):
        if properties.get('isGroup'):
            continue
        missing = {name: deepcopy(value) for name, value in default_properties.items()
                   if name not in properties}
        if missing:
            properties.update(missing)
            # properties is a dict, notify persistence machinery of change
            storage[user_id] = properties
            updated += 1
    logger.info('Added missing memberdata properties to {0} member(s).'.format(updated))
