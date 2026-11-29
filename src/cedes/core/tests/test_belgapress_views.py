# -*- coding: utf-8 -*-

from cedes.core.belgapress.views import BELGAPRESS_AUTH_INFOS_ATTR
from cedes.core.testing import CEDES_CORE_INTEGRATION_TESTING
from cedes.core.tests.utils import BelgaPressDataMixin
from cedes.core.tests.utils import LABEL_ID
from datetime import date
from datetime import datetime
from datetime import timedelta
from io import BytesIO
from plone import api
from plone.app.testing import setRoles
from plone.app.testing import TEST_USER_ID
from PyPDF2 import PdfReader
from unittest import mock
from xml.etree import ElementTree
from zope.component import getMultiAdapter

import json
import os
import unittest


API_URL = 'https://capi.belga.press/belgapress/api'
ARTICLE_UUID = 'e5433a00-4ec2-4438-b8cf-a9bce3059f0d'
IMAGES_ARTICLE_UUID = 'b1d2e3f4-0000-1111-2222-333344445555'


def _references(number, kind='clipping:page'):
    """References of an attachment, href formats come from Products.cedes comments."""
    return [
        {'representation': 'ORIGINAL', 'href': 'https://3.ssl.belga.be/{0}:{1}:png:x2400?v=1'.format(kind, number)},
        {'representation': 'SMALL', 'href': 'https://0.ssl.belga.be/{0}:{1}:png:250x250?v=1'.format(kind, number)},
    ]


def _article(attachments):
    return {
        'sourceId': 12,
        'source': 'Le Soir',
        'publishDate': '2023-03-20T00:00:00',
        'title': 'ÉCONOMIE BELGE\nEN 2023',
        'lead': 'Le résumé',
        'page': 5,
        'authors': ['JEAN DUPONT'],
        'wordCount': 120,
        'body': '<div><h1>Titre</h1><p>Le résumé</p>'
                '<p>Un paragraphe assez long pour ne pas être considéré comme un sous-titre.</p>'
                '<p>Sous-titre</p><p>JEAN DUPONT</p></div>',
        'attachments': attachments,
    }


# label 501: one article with 2 pages and a clipping, label 502: one article with an image
API_RESPONSES = {
    '/users/97906/labels': {'data': [{'id': 501, 'name': 'Economie'}]},
    '/newsobjects?tagid=501': {'data': [{'uuid': ARTICLE_UUID}]},
    '/newsobjects?tagid=501&types=CLIPPING': {'data': [
        {'uuid': 'clipping-uuid',
         'attachments': [{'type': 'Clipping', 'references': _references(49392, 'bpmedia:composition')}]}]},
    '/users/92568/clippings/clipping-uuid/related': {'data': [{'uuid': ARTICLE_UUID}]},
    '/newsobjects/' + ARTICLE_UUID: _article([
        {'type': 'Page', 'references': _references(51534400)},
        {'type': 'Page', 'references': _references(51534399)},
        {'type': 'Image', 'references': _references(1, 'bpmedia:image')}]),
    '/newsobjects?tagid=502': {'data': [{'uuid': IMAGES_ARTICLE_UUID}]},
    '/newsobjects?tagid=502&types=CLIPPING': {'data': []},
    '/newsobjects/' + IMAGES_ARTICLE_UUID: _article([
        {'type': 'Image', 'references': _references(7, 'bpmedia:image')}]),
}


def _belgapress_response(uri, method, body, headers):
    """Answer of httplib2.Http().request like belga.press."""
    return {'status': '200'}, json.dumps(API_RESPONSES[uri[len(API_URL):]]).encode('utf-8')


def _run_command(args):
    """curl and gs write the file they produce."""
    if args[0] == 'curl':
        output = args[args.index('-o') + 1]
    else:
        output = [arg for arg in args if arg.startswith('-sOutputFile=')][0].split('=', 1)[1]
    with open(output, 'wb') as output_file:
        output_file.write(b'downloaded')
    return 0


class BelgaPressViewsTestCase(BelgaPressDataMixin, unittest.TestCase):

    layer = CEDES_CORE_INTEGRATION_TESTING

    def setUp(self):
        self.portal = self.layer['portal']
        self.request = self.layer['request']
        setRoles(self.portal, TEST_USER_ID, ['Manager'])
        self.setUpBelgaPressPath()


class TestBelgaPressView(BelgaPressViewsTestCase):

    def setUp(self):
        super(TestBelgaPressView, self).setUp()
        # belga.press API and SSO, curl and ghostscript are external
        http_patcher = mock.patch('cedes.core.belgapress.views.http')
        self.http = http_patcher.start()
        self.addCleanup(http_patcher.stop)
        self.http.Http.return_value.request.side_effect = _belgapress_response
        subprocess_patcher = mock.patch('cedes.core.belgapress.views.subprocess')
        self.subprocess = subprocess_patcher.start()
        self.addCleanup(subprocess_patcher.stop)
        self.subprocess.check_output.return_value = b'{"access_token": "token", "expires_in": 300}'
        self.subprocess.call.side_effect = _run_command
        self.view = self.portal.restrictedTraverse('@@belgapress')

    def test__get_auth_token(self):
        self.assertEqual(self.view._get_auth_token(), 'token')
        curl_args = self.subprocess.check_output.call_args.args[0]
        self.assertEqual(curl_args[0], 'curl')
        self.assertIn('grant_type=client_credentials', curl_args)
        self.assertIn('client_id=belgapress-api-customer-unamur-cedes', curl_args)
        # token is reused until it expires
        self.assertEqual(self.view._get_auth_token(), 'token')
        self.assertEqual(self.subprocess.check_output.call_count, 1)
        auth_infos = getattr(self.portal, BELGAPRESS_AUTH_INFOS_ATTR)
        auth_infos['expires_in'] = datetime.now() - timedelta(seconds=1)
        self.assertEqual(self.view._get_auth_token(), 'token')
        self.assertEqual(self.subprocess.check_output.call_count, 2)

    def test_get_articles_xml(self):
        articles = self.view.get_articles_xml(LABEL_ID, {'tree': ''})
        # one record by page, clipping and pages sorted on page number, images are ignored
        self.assertEqual([article[0].get('id') for article in articles],
                         ['a9bce3059f0d_1', 'a9bce3059f0d_2', 'a9bce3059f0d_3'])
        self.assertEqual([article[2] for article in articles],
                         [_references(49392, 'bpmedia:composition')[0]['href'],
                          _references(51534399)[0]['href'],
                          _references(51534400)[0]['href']])
        article_xml, html, img_url, img_name, small_img_url, small_img_name = articles[0]
        self.assertEqual(article_xml.findtext('article_title'), 'Économie belge en 2023')
        self.assertEqual(article_xml.findtext('article_author'), 'Jean Dupont')
        self.assertEqual(article_xml.findtext('article_publication'), 'Le Soir')
        self.assertEqual(article_xml.findtext('article_date'), '2023-03-20T00:00:00')
        self.assertEqual(article_xml.findtext('article_words'), '120')
        self.assertEqual(article_xml.findtext('article_page'), '5')
        self.assertEqual(article_xml.findtext('article_label_id'), LABEL_ID)
        self.assertEqual(img_name, 'a9bce3059f0d_1.jpeg')
        self.assertEqual(small_img_url, _references(49392, 'bpmedia:composition')[1]['href'])
        self.assertEqual(small_img_name, 'a9bce3059f0d_1_small.jpeg')
        # title, summary and author are removed from the HTML, short paragraphs are subtitles
        self.assertNotIn('<h1>', html)
        self.assertNotIn('Le résumé', html)
        self.assertNotIn('JEAN DUPONT', html)
        self.assertIn('<h5>Sous-titre</h5>', html)
        self.assertIn('<p>Un paragraphe assez long', html)
        # without page nor clipping, images are used
        articles = self.view.get_articles_xml('502', {'tree': ''})
        self.assertEqual([(article[0].get('id'), article[2]) for article in articles],
                         [('333344445555_1', _references(7, 'bpmedia:image')[0]['href'])])

    def test_synchronize(self):
        sync_status = self.view.synchronize()
        self.assertEqual(sync_status, {'errors': [], 'art_count': 3, 'new_art': 3, 'warns': []})
        # API is called with the token
        headers = self.http.Http.return_value.request.call_args.args[3]
        self.assertEqual(headers['Authorization'], 'Bearer token')
        root = ElementTree.parse(os.path.join(self.belgapress_path, 'metadatas.xml')).getroot()
        folder = root.find('folder')
        self.assertEqual(folder.get('id'), LABEL_ID)
        self.assertEqual(folder.findtext('folder_name'), 'Economie')
        self.assertEqual(folder.findtext('folder_articlecount'), '3')
        self.assertEqual([article.get('id') for article in folder.findall('article')],
                         ['a9bce3059f0d_1', 'a9bce3059f0d_2', 'a9bce3059f0d_3'])
        # HTML is stored, page image is downloaded and converted to PDF, small image is downloaded
        label_path = os.path.join(self.belgapress_path, LABEL_ID)
        for filename in ('a9bce3059f0d_1.html', 'a9bce3059f0d_1.jpeg',
                         'a9bce3059f0d_1.pdf', 'a9bce3059f0d_1_small.jpeg'):
            self.assertTrue(os.path.exists(os.path.join(label_path, filename)), filename)
        gs_args = self.subprocess.call.call_args_list[1].args[0]
        self.assertEqual(gs_args[0], 'gs')
        self.assertIn('(%s) viewJPEG' % os.path.join(label_path, 'a9bce3059f0d_1.jpeg'), gs_args)
        self.assertIn('-sOutputFile=%s' % os.path.join(label_path, 'a9bce3059f0d_1.pdf'), gs_args)
        # previous metadatas.xml is backed up
        self.assertEqual(len(os.listdir(os.path.join(self.belgapress_path, 'backups'))), 1)
        # downloaded articles are not downloaded again
        self.subprocess.call.reset_mock()
        self.assertEqual(self.view.synchronize()['new_art'], 0)
        self.subprocess.call.assert_not_called()
        # unless synchronization is forced
        self.assertEqual(self.view.synchronize(force=1)['new_art'], 3)
        # by article: image, PDF and small image
        self.assertEqual(self.subprocess.call.call_count, 9)


class TestXmlToPloneView(BelgaPressViewsTestCase):

    def setUp(self):
        super(TestXmlToPloneView, self).setUp()
        self.write_synchronized_articles()
        self.label_path = os.path.join(self.belgapress_path, LABEL_ID)
        self.folder = api.content.create(container=self.portal, type='Folder', id='revue', title='Revue')
        self.view = self.folder.restrictedTraverse('@@xml-to-plone')

    def test_upload_article(self):
        article = self.view.upload_article(LABEL_ID, 'f0d_1')
        self.assertEqual(article.portal_type, 'ArticlePayant')
        self.assertEqual(article.getId(), 'f0d_1')
        self.assertEqual(article.title, 'Article un')
        self.assertEqual(article.description, 'Résumé un')
        self.assertEqual(article.cr_author, 'Jean Dupont')
        self.assertEqual(article.cr_periodical, 'Le Soir')
        self.assertEqual(article.cr_words_nb, '120')
        self.assertEqual(article.cr_periodical_pp, '5')
        self.assertEqual(article.cr_date, date(2023, 3, 20))
        self.assertEqual(article.cr_html_preview.raw, '<p>Texte un</p>')
        with open(os.path.join(self.label_path, 'f0d_1.pdf'), 'rb') as pdf_file:
            self.assertEqual(article.file.data, pdf_file.read())
        self.assertEqual(article.file.filename, 'f0d_1.pdf')
        # cleaned HTML is used when available, an article without PDF has no file
        os.remove(os.path.join(self.label_path, 'f0d_2.pdf'))
        article = self.view.upload_article(LABEL_ID, 'f0d_2')
        self.assertEqual(article.cr_html_preview.raw, '<p>Texte deux nettoyé</p>')
        self.assertIsNone(article.file)

    def test_merge_and_upload_articles(self):
        items = [(1, 'f0d_1', LABEL_ID), (2, 'f0d_2', LABEL_ID), (3, 'f0d_3', LABEL_ID)]
        article = self.view.merge_and_upload_articles('f0d_1-f0d_2-f0d_3', items, option='htmlpdf')
        # HTML of every article, following articles start with their title
        self.assertEqual(
            article.cr_html_preview.raw,
            '<p>Texte un</p>'
            '<h1 class="documentFirstHeading">Article deux</h1><p>Texte deux nettoyé</p>'
            '<h1 class="documentFirstHeading">Article trois</h1><p>Texte trois</p>')
        self.assertEqual(article.cr_author, 'Jean Dupont, Marie Durant')
        self.assertEqual(article.cr_periodical_pp, '5,6')
        self.assertEqual(article.cr_date, date(2023, 3, 20))
        # PDF pages of every article, f0d_3 has the same PDF as f0d_1, it is added once
        self.assertEqual(len(PdfReader(BytesIO(article.file.data)).pages), 3)
        # 'pdf': HTML of first article, grouped PDF
        article = self.view.merge_and_upload_articles('grouped-pdf', items[:2], option='pdf')
        self.assertEqual(article.cr_html_preview.raw, '<p>Texte un</p>')
        self.assertEqual(len(PdfReader(BytesIO(article.file.data)).pages), 3)
        # 'html': grouped HTML, PDF of first article
        article = self.view.merge_and_upload_articles('grouped-html', items[:2], option='html')
        self.assertEqual(
            article.cr_html_preview.raw,
            '<p>Texte un</p><h1 class="documentFirstHeading">Article deux</h1><p>Texte deux nettoyé</p>')
        self.assertEqual(len(PdfReader(BytesIO(article.file.data)).pages), 1)


class TestDownloadArticlePDFView(BelgaPressViewsTestCase):

    def test___call__(self):
        self.write_synchronized_articles()
        view = getMultiAdapter((self.portal, self.request), name='download-article-pdf')
        with open(os.path.join(self.belgapress_path, LABEL_ID, 'f0d_1.pdf'), 'rb') as pdf_file:
            self.assertEqual(view(folderId=LABEL_ID, articleId='f0d_1'), pdf_file.read())
        self.assertEqual(self.request.response.getHeader('Content-Type'), 'application/pdf')
        self.assertEqual(view(folderId=LABEL_ID, articleId='unknown'), 'Pas de PDF')


class TestDownloadArticleImageView(BelgaPressViewsTestCase):

    def test___call__(self):
        self.write_synchronized_articles()
        view = getMultiAdapter((self.portal, self.request), name='download-article-image')
        self.assertEqual(view(folderId=LABEL_ID, articleId='f0d_1'), b'small jpeg')
        self.assertEqual(self.request.response.getHeader('Content-Type'), 'image/jpeg')
        self.assertEqual(view(folderId=LABEL_ID, articleId='unknown'), '')
