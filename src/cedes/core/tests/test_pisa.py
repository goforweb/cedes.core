# -*- coding: utf-8 -*-

from cedes.core.pisa import generate_pdf
from cedes.core.testing import CEDES_CORE_FUNCTIONAL_TESTING
from cedes.core.utils import get_intid
from cedes.core.utils import richtextval
from io import BytesIO
from PIL import Image as PILImage
from plone import api
from plone.app.testing import setRoles
from plone.app.testing import TEST_USER_ID
from plone.namedfile.file import NamedBlobImage
from PyPDF2 import PdfReader
from unittest import mock
from z3c.relationfield.relation import RelationValue

import os
import shutil
import tempfile
import transaction
import unittest


# RGB, an image with transparency is 2 images in the PDF (image and its mask)
_png = BytesIO()
PILImage.new('RGB', (1, 1), 'white').save(_png, 'PNG')
PNG = _png.getvalue()


class TestPisa(unittest.TestCase):

    layer = CEDES_CORE_FUNCTIONAL_TESTING

    def setUp(self):
        self.portal = self.layer['portal']
        setRoles(self.portal, TEST_USER_ID, ['Manager'])
        # generated PDF are stored in BUILDOUT_DIR/var/dossier-structure
        self.pdf_path = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.pdf_path)
        patcher = mock.patch('cedes.core.pisa.DOSSIER_STRUCTURE_PATH', self.pdf_path)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_generate_pdf(self):
        folder = api.content.create(container=self.portal, type='Folder', id='dossiers', title='Dossiers')
        # published at creation (two_states_private_workflow initial state)
        resource = api.content.create(container=folder, type='ArticleGratuit', id='article', title='Mon article')
        dossier = api.content.create(container=folder, type='DossierStructure', id='dossier', title='Mon dossier')
        private_point = api.content.create(container=dossier, type='Point', id='private', title='Point privé')
        api.content.transition(obj=private_point, transition='retract')
        point = api.content.create(container=dossier, type='Point', id='point', title='Mon point')
        # article text with an image of the site, committed images are streamed
        image = api.content.create(container=folder, type='Image', id='photo', title='Photo',
                                   image=NamedBlobImage(PNG, filename='photo.png'))
        paying = api.content.create(
            container=folder, type='ArticlePayant', id='paying', title='Mon article payant',
            cr_html_preview=richtextval(
                '<p>Texte</p><img src="{0}/@@images/image" />'.format(image.absolute_url())))
        point.cf_resources = [RelationValue(get_intid(resource)), RelationValue(get_intid(paying))]
        # committed blobs are streamed, as in production
        transaction.commit()
        api.content.create(container=point, type='Point', id='sub-point', title='Mon sous-point')
        generate_pdf(dossier)
        pdf_file_path = os.path.join(self.pdf_path, 'dossier.pdf')
        text = ''.join(page.extract_text() for page in PdfReader(pdf_file_path).pages)
        self.assertIn('Mon dossier', text)
        self.assertIn('Mon article', text)
        # private points are not in the PDF but numbered like in the dossier view
        self.assertNotIn('Point privé', text)
        self.assertIn('2 Mon point', text)
        self.assertIn('2.1 Mon sous-point', text)
        # images of the site are in the PDF: type images of the 2 resources and the
        # image of the article, reportlab nests them in forms, not seen by PyPDF2 page.images
        with open(pdf_file_path, 'rb') as pdf_file:
            self.assertEqual(pdf_file.read().count(b'/Subtype /Image'), 3)
