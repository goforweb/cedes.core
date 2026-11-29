# -*- coding: utf-8 -*-

from PyPDF2 import PdfWriter
from unittest import mock

import os
import shutil
import tempfile


LABEL_ID = '501'

METADATAS_XML = """<PB>
<folder id="501">
  <folder_name>Economie</folder_name>
  <folder_articlecount>3</folder_articlecount>
  <article id="f0d_1">
    <article_title>Article un</article_title>
    <article_abstract>Résumé un</article_abstract>
    <article_author>Jean Dupont</article_author>
    <article_publication>Le Soir</article_publication>
    <article_words>120</article_words>
    <article_page>5</article_page>
    <article_date>2023-03-20T00:00:00</article_date>
    <article_price>0</article_price>
  </article>
  <article id="f0d_2">
    <article_title>Article deux</article_title>
    <article_abstract>Résumé deux</article_abstract>
    <article_author>Marie Durant</article_author>
    <article_publication>Le Soir</article_publication>
    <article_words>80</article_words>
    <article_page>6</article_page>
    <article_date>2023-03-20T00:00:00</article_date>
    <article_price>0</article_price>
  </article>
  <article id="f0d_3">
    <article_title>Article trois</article_title>
    <article_abstract>Résumé trois</article_abstract>
    <article_author>Jean Dupont</article_author>
    <article_publication>Le Soir</article_publication>
    <article_words>60</article_words>
    <article_page>5</article_page>
    <article_date>2023-03-21T00:00:00</article_date>
    <article_price>0</article_price>
  </article>
</folder>
</PB>"""


def make_pdf(path, pages):
    writer = PdfWriter()
    for i in range(pages):
        writer.add_blank_page(width=72 * (i + 1), height=72)
    with open(path, 'wb') as pdf_file:
        writer.write(pdf_file)


class BelgaPressDataMixin(object):
    """Store belga.press data in a temporary directory instead of BUILDOUT_DIR/var/belgapress."""

    def setUpBelgaPressPath(self):
        self.belgapress_path = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.belgapress_path)
        patcher = mock.patch.multiple(
            'cedes.core.belgapress.views',
            BELGAPRESS_PATH=self.belgapress_path,
            BELGAPRESS_BACKUP_PATH=os.path.join(self.belgapress_path, 'backups'))
        patcher.start()
        self.addCleanup(patcher.stop)

    def write_synchronized_articles(self):
        """Files of label 501 like synchronize stores them, f0d_3 has the same PDF as f0d_1."""
        label_path = os.path.join(self.belgapress_path, LABEL_ID)
        os.mkdir(label_path)
        with open(os.path.join(self.belgapress_path, 'metadatas.xml'), 'w') as xml_file:
            xml_file.write(METADATAS_XML)
        htmls = {'f0d_1.html': '<p>Texte un</p>',
                 'f0d_2.html': '<p>Texte deux</p>',
                 'f0d_2.html.clean.html': '<p>Texte deux nettoyé</p>',
                 'f0d_3.html': '<p>Texte trois</p>'}
        for filename, html in htmls.items():
            with open(os.path.join(label_path, filename), 'w', encoding='utf-8') as html_file:
                html_file.write(html)
        make_pdf(os.path.join(label_path, 'f0d_1.pdf'), pages=1)
        make_pdf(os.path.join(label_path, 'f0d_2.pdf'), pages=2)
        shutil.copyfile(os.path.join(label_path, 'f0d_1.pdf'), os.path.join(label_path, 'f0d_3.pdf'))
        with open(os.path.join(label_path, 'f0d_1_small.jpeg'), 'wb') as image_file:
            image_file.write(b'small jpeg')
