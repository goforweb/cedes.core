# -*- coding: utf-8 -*-

import os


BELGAPRESS_AUTH_CLIENT_ID = 'belgapress-api-customer-unamur-cedes'
# not stored in the code (public repository), set it in the instance environment
BELGAPRESS_AUTH_CLIENT_SECRET = os.environ.get('BELGAPRESS_AUTH_CLIENT_SECRET', '')
BELGAPRESS_AUTH_URL = 'https://sso.ssl.belga.be/auth/realms/belga/protocol/openid-connect/token'
BELGAPRESS_API_URL = 'https://capi.belga.press/belgapress/api'
BELGAPRESS_API_LABELS_USER_ID = '97906'
BELGAPRESS_API_USER_ID = '92568'

DATA_PATH = os.environ['BUILDOUT_DIR']
BELGAPRESS_PATH = os.path.join(DATA_PATH, 'var/belgapress')
BELGAPRESS_XML_FILE_PATH = os.path.join(BELGAPRESS_PATH, "metadatas.xml")

BELGAPRESS_DO_BACKUP = True
BELGAPRESS_BACKUP_PATH = os.path.join(BELGAPRESS_PATH, 'backups')

PRINT_BELGAPRESS_REQUEST = False
FOLDER_TO_PRINT = ''
ARTICLE_TO_PRINT = ''


def create_xml_file(path=BELGAPRESS_PATH):
    xml_file_path = os.path.join(path, "metadatas.xml")
    if not os.path.exists(path):
        os.mkdir(path)
    if not os.path.exists(xml_file_path):
        with open(xml_file_path, 'w') as xmlfile:
            xmlfile.write('<PB></PB>')
