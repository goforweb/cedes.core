# -*- coding: utf-8 -*-
#
# Copyright (c) 2022 by GoForWeb.be
#
# GNU General Public License (GPL)
#

from cedes.core.belgapress.config import ARTICLE_TO_PRINT
from cedes.core.belgapress.config import BELGAPRESS_API_LABELS_USER_ID
from cedes.core.belgapress.config import BELGAPRESS_API_URL
from cedes.core.belgapress.config import BELGAPRESS_API_USER_ID
from cedes.core.belgapress.config import BELGAPRESS_AUTH_CLIENT_ID
from cedes.core.belgapress.config import BELGAPRESS_AUTH_CLIENT_SECRET
from cedes.core.belgapress.config import BELGAPRESS_AUTH_URL
from cedes.core.belgapress.config import BELGAPRESS_BACKUP_PATH
from cedes.core.belgapress.config import BELGAPRESS_DO_BACKUP
from cedes.core.belgapress.config import BELGAPRESS_PATH
from cedes.core.belgapress.config import create_xml_file
from cedes.core.belgapress.config import FOLDER_TO_PRINT
from cedes.core.belgapress.config import PRINT_BELGAPRESS_REQUEST
from cedes.core.utils import richtextval
from datetime import datetime
from datetime import timedelta
from io import BytesIO
from plone import api
from plone.dexterity.utils import createContentInContainer
from plone.namedfile import NamedBlobFile
from Products.Five import BrowserView
from PyPDF2 import PdfReader
from PyPDF2 import PdfWriter
from urllib.parse import urlparse
from xml.etree import ElementTree

import httplib2 as http
import json
import logging
import lxml.html
import os
import shutil
import subprocess
import time


logger = logging.getLogger('CeDES Belgapress')

BELGAPRESS_AUTH_INFOS_ATTR = "belgapress_auth_infos"


def _metadatas_path():
    return os.path.join(BELGAPRESS_PATH, "metadatas.xml")


class BelgaPressView(BrowserView):
    """
      This manage functionnality around Belgapress
    """
    def __init__(self, context, request):
        self.context = context
        self.request = request
        self.portal = api.portal.get()
        create_xml_file(BELGAPRESS_PATH)

    def _get_auth_token(self):
        """ """
        auth_infos = getattr(self.portal, BELGAPRESS_AUTH_INFOS_ATTR, {})
        if not auth_infos or auth_infos['expires_in'] < datetime.now():
            logger.info('Getting authentication token')
            # same request as Products.cedes, curl is called without shell
            result = subprocess.check_output(
                ['curl', '--request', 'POST',
                 '--url', BELGAPRESS_AUTH_URL,
                 '--header', 'Content-Type: application/x-www-form-urlencoded',
                 '--data', 'grant_type=client_credentials',
                 '--data', 'client_id=%s' % BELGAPRESS_AUTH_CLIENT_ID,
                 '--data', 'client_secret=%s' % BELGAPRESS_AUTH_CLIENT_SECRET])
            result = json.loads(result)
            auth_infos['access_token'] = result['access_token']
            # store that expires_in is 60 seconds before real expires_in
            # so we may probably execute one last request
            auth_infos['expires_in'] = datetime.now() + timedelta(seconds=result['expires_in'] - 60)
            setattr(self.portal, BELGAPRESS_AUTH_INFOS_ATTR, auth_infos)
        return auth_infos['access_token']

    def _send_json_request(self, path, extra_headers={}, return_as_raw=False):
        """Send a json request and returns decoded response."""
        headers = {
            'Accept': 'application/json',
            'Content-Type': 'application/json; charset=UTF-8',
            'Cache-Control': 'no-store',
            'Pragma': 'no-cache',
            'X-Belga-Context': 'API',
            'expires': 'Mon, 26 Jul 1997 05:00:00 GMT',
            'Authorization': "Bearer %s" % self._get_auth_token(),
        }
        headers.update(extra_headers)

        url = BELGAPRESS_API_URL
        target = urlparse(url + path)
        method = 'GET'
        body = ''

        h = http.Http()
        logger.info("Executing JSON call '%s'" % path)
        response, content = h.request(
            target.geturl(),
            method,
            body,
            headers)
        if not return_as_raw and content:
            return json.loads(content)
        else:
            return content

    def synchronize(self, force=0):
        """Synchronize folders on the FS with belgapress."""
        data = self._send_json_request(path='/users/%s/labels' % BELGAPRESS_API_LABELS_USER_ID)
        # recreates the metadatas xml file
        root = ElementTree.Element("PB")
        publications = {'tree': ''}
        sync_status = {'errors': [], 'art_count': 0, 'new_art': 0, 'warns': []}

        for label in data['data']:
            logger.info("Treating label '%s' ('%s')" % (label.get('name'), label.get('id')))
            # creates the folder metadata
            folder = ElementTree.SubElement(root, "folder")
            label_id = str(label.get('id'))
            folder.set("id", label_id)
            ElementTree.SubElement(folder, "folder_name").text = label.get('name')
            # creates the directory if it does not exists
            folder_path = os.path.join(BELGAPRESS_PATH, label_id)
            if not os.path.exists(folder_path):
                os.mkdir(folder_path)

            # creates the articles metadata
            articles = self.get_articles_xml(label_id, publications)
            ElementTree.SubElement(folder, "folder_articlecount").text = str(len(articles))

            for article, articleHTML, img_url, img_name, small_img_url, small_img_name in articles:
                sync_status['art_count'] += 1
                folder.append(article)
                logger.info("Treating     '%s'" % article.get('id'))
                article_id = article.get('id')

                down_status = self._treat_html_pdf(
                    label_id, article_id, articleHTML, img_url, img_name, small_img_url, small_img_name, force=force)
                if down_status.get('new_art'):
                    sync_status['new_art'] += 1

        if BELGAPRESS_DO_BACKUP:
            self._backup_GP(_metadatas_path(), BELGAPRESS_BACKUP_PATH, suffix=True)

        base_new = ElementTree.ElementTree(root)
        base_new.write(_metadatas_path(), 'utf-8')

        return sync_status

    def _compute_article_id(self, article_uuid, i=1):
        """ """
        return "%s_%d" % (article_uuid.split('-')[-1], i)

    def _get_articles_for(self, label_id):
        """ """
        path = '/newsobjects?tagid={0}'.format(label_id)
        articles = self._send_json_request(path=path)
        if not articles:
            return []
        return articles['data']

    def _get_clippings(self, label_id):
        """ """
        path = '/newsobjects?tagid=%s&types=CLIPPING' % label_id
        clippings = self._send_json_request(path=path)
        res = {}
        if not clippings:
            return res
        # for each clipping get back to the article and build a dict with
        # article_uuid as key and list of clippings as values
        for clipping in clippings['data']:
            articles = self._send_json_request(
                path='/users/%s/clippings/%s/related'
                % (BELGAPRESS_API_USER_ID, clipping['uuid']))
            if articles and articles.get('data'):
                article = articles.get('data')[0]
                if article['uuid'] not in res:
                    res[article['uuid']] = []
                res[article['uuid']] += clipping['attachments']
        return res

    def _clean_html(self, articleHTML, article_xml):
        """We receive entire HTML, try to remove relevant parts :
           - title;
           - summary;
           - author."""
        if not articleHTML:
            return articleHTML

        tree = lxml.html.fromstring(articleHTML)
        children = tree.getchildren()
        # we will clean first 2 tags
        if not len(children) >= 2:
            return articleHTML

        # remove leading 'h1'
        h1 = children[0]
        if h1.tag == 'h1':
            h1.getparent().remove(h1)

        # remove first p if it is equal to the summary
        firstp = children[1]
        if firstp.tag == 'p' and firstp.text == article_xml.findtext('article_abstract'):
            firstp.getparent().remove(firstp)

        # remove last tag if it is the author
        lastp = children[-1]
        # article_author has been capitalized so compare lowers
        if lastp.tag == 'p' and (lastp.text and
                                 lastp.text.lower().strip() == article_xml.findtext('article_author').lower()):
            lastp.getparent().remove(lastp)

        # find subtitles, if text's length is < 50 characters, we consider it is a subtitle
        for child in children:
            if child.text and len(child.text) <= 50:
                child.tag = 'h5'

        return ''.join([lxml.html.tostring(x, encoding='unicode', pretty_print=True, method='xml')
                        for x in tree.iterchildren()])

    def _capitalize_author(self, author):
        """Make sure we have Gauthier Bastien, not GAUTHIER BASTIEN or whatever."""
        res = [name.capitalize() for name in author.split(' ')]
        return ' '.join(res)

    def get_articles_xml(self, label_id, publications):
        """ """
        # instanciate 'xml-to-plone' once
        xml_to_plone = self.context.restrictedTraverse('@@xml-to-plone')
        # now get articles by version
        res = []
        articles = self._get_articles_for(label_id)
        clippings = self._get_clippings(label_id)
        for article in articles:
            # query to get full article infos
            article_uuid = article.get('uuid')
            full_article = self._send_json_request('/newsobjects/%s' % article_uuid)
            # we will generate one record by page
            # for pages (images), we check if we have clippings or we take default pages
            # check if we have custom clippings
            pages = clippings.get(article_uuid, [])
            # keep clippings AND default pages
            pages += [attach for attach in full_article['attachments']
                      if attach.get('type') == "Page"]
            # pages are not sorted...
            # if we found pages, of type "Page", use this sort
            if pages:
                # sort it using probably page number, pages are like:
                # https://0.ssl.belga.be/clipping:page:51534400:png:250x250?v=6411ae42&m=jhbfgglg
                # https://3.ssl.belga.be/clipping:page:51534399:png:x2400?v=6411ae42&m=pginmdeo
                # in clippings, url is like
                # https://1.ssl.belga.be/bpmedia:composition:49392:150x150?v=6411ae42&m=blclfeob
                pages.sort(key=lambda x: x['references'][0]['href'].replace(
                    'composition', 'page').split(':page:')[1].split(':')[0])
            else:
                pages += [attach for attach in full_article['attachments']
                          if attach.get('type') == "Image"]
            i = 1
            for page in pages:
                # generate a local article_id based in article_id that is like
                # e5433a00-4ec2-4438-b8cf-a9bce3059f0d
                # take the last part and append a counter
                article_id = self._compute_article_id(article_uuid, i)
                article_xml = ElementTree.Element("article", {'id': article_id})
                # XXX not used?
                ElementTree.SubElement(article_xml, "article_index").text = '?'
                ElementTree.SubElement(article_xml, "article_pubid").text = str(full_article.get('sourceId'))
                ElementTree.SubElement(article_xml, "article_publication").text = full_article.get('source')
                ElementTree.SubElement(article_xml, "article_date").text = full_article.get('publishDate')
                article_title = full_article.get('title').replace('\n', ' ')
                if article_title.isupper():
                    article_title = article_title.capitalize()
                ElementTree.SubElement(article_xml, "article_title").text = article_title
                ElementTree.SubElement(article_xml, "article_abstract").text = full_article.get('lead')
                ElementTree.SubElement(article_xml, "article_page").text = str(full_article.get('page'))
                # XXX not used?
                ElementTree.SubElement(article_xml, "article_mode").text = '?'
                # XXX not used?
                ElementTree.SubElement(article_xml, "article_price").text = '0'
                ElementTree.SubElement(article_xml, "article_label_id").text = label_id

                author = ", ".join(full_article.get('authors') or [])
                ElementTree.SubElement(article_xml, "article_author").text = \
                    author and self._capitalize_author(author) or ''

                # when the article has no body, keep the number of words of current metadatas.xml
                if full_article.get('body'):
                    article_words = str(full_article['wordCount'])
                    articleHTML = self._clean_html(full_article.get('body'), article_xml)
                else:
                    article_info = xml_to_plone._get_article_information(label_id, article_id)
                    article_words = article_info and article_info['article_words'] or ''
                    articleHTML = ''
                ElementTree.SubElement(article_xml, "article_words").text = article_words

                # Page is an image, get the "ORIGINAL" and "SMALL" references
                original = [ref for ref in page['references']
                            if ref["representation"] == "ORIGINAL"]
                img_url = original and original[0]['href'] or None
                img_name = None
                if img_url:
                    img_name = "%s.jpeg" % article_id
                small = [ref for ref in page['references']
                         if ref["representation"] == "SMALL"]
                small_img_url = small and small[0]['href'] or None
                small_img_name = None
                if small_img_url:
                    small_img_name = "%s_small.jpeg" % article_id

                res.append((article_xml, articleHTML, img_url, img_name, small_img_url, small_img_name))
                i += 1
        return res

    def _verbose(self, message, error=False, force=False, folder_id='', article_id=''):
        """
          To be used only on the test site
          print the message when  - force == True
                                  - FOLDER_TO_PRINT and ARTICLE_TO_PRINT are not null
                                  - FOLDER_TO_PRINT is not null and current folder_id == FOLDER_TO_PRINT
                                  - ARTICLE_TO_PRINT is not null and current article_id == ARTICLE_TO_PRINT
          logger.info() or logger.error() is used following the error parameter
        """
        if not PRINT_BELGAPRESS_REQUEST:
            return False

        print_method = logger.info
        if error:
            print_method = logger.error

        if force:
            print_method(message)
        elif FOLDER_TO_PRINT and ARTICLE_TO_PRINT:
            print_method(message)
        elif FOLDER_TO_PRINT and folder_id == FOLDER_TO_PRINT:
            print_method(message)
        elif ARTICLE_TO_PRINT and article_id == ARTICLE_TO_PRINT:
            print_method(message)
        return True

    def _treat_html_pdf(self,
                        label_id,
                        article_id,
                        articleHTML,
                        img_url,
                        img_name,
                        small_img_url,
                        small_img_name,
                        force=0):
        """ """
        down_status = {'new_art': False,
                       'errors': [],
                       'warns': []}
        article_html_path = os.path.join(BELGAPRESS_PATH, label_id, article_id + '.html')
        if force == 1 or not os.path.exists(article_html_path) or os.path.getsize(article_html_path) == 0:
            down_status['new_art'] = True
            if articleHTML is None:
                self._verbose("no html: label_id=%s, article_id=%s" % (label_id, article_id),
                              error=True, folder_id=label_id, article_id=article_id)
                articleHTML = ''
            with open(article_html_path, 'w', encoding='utf-8') as htmlfile:
                htmlfile.write(articleHTML)

        article_pdf_path = os.path.join(BELGAPRESS_PATH, label_id, article_id + '.pdf')
        article_error_path = os.path.join(BELGAPRESS_PATH, label_id, article_id + '.error')

        # removes the error file if previous error occured
        if os.path.exists(article_error_path):
            os.remove(article_error_path)
            force = 1

        # download image and turn it to pdf if not already there
        if img_url and (force == 1 or not os.path.exists(article_pdf_path)):
            img_path = os.path.join(BELGAPRESS_PATH, label_id, img_name)
            subprocess.call(['curl', img_url, '-o', img_path])
            subprocess.call(
                ['gs', '-q', '-dNOSAFER', '-sPAPERSIZE=letter', '-dNOPAUSE', '-dBATCH',
                 '-sDEVICE=pdfwrite', '-sOutputFile=%s' % article_pdf_path,
                 'viewjpeg.ps', '-c', '(%s) viewJPEG' % img_path])
            if small_img_url:
                small_img_path = os.path.join(BELGAPRESS_PATH, label_id, small_img_name)
                subprocess.call(['curl', small_img_url, '-o', small_img_path])
        return down_status

    # copy the file in path with eventually date suffix
    def _backup_GP(self, filepath, path, suffix=False):
        """ """
        if not os.path.exists(filepath):
            logger.error("Error in backupPB: file to backup doesn't exist '%s'" % filepath)
            return
        if not os.path.exists(path):
            os.makedirs(path)
        filename = os.path.basename(filepath)
        if suffix:
            filename = "%s.%s" % (time.strftime('%Y%m%d%H%M%S',
                                                time.localtime(os.path.getmtime(filepath))),
                                  filename)
        dest = os.path.join(path, filename)
        try:
            shutil.copyfile(filepath, dest)
        except Exception as exc:
            logger.error("Cannot copy '%s' to '%s': '%s'" % (filepath, dest, exc))


class XmlToPloneView(BrowserView):
    """
      This manage functionnality around xml_to_plone
    """
    def getFoldersInformation(self):
        res = []
        create_xml_file(BELGAPRESS_PATH)
        xmlTree = ElementTree.parse(_metadatas_path())
        root = xmlTree.getroot()
        for element in root.findall('folder'):
            # calculate the price of a folder
            folder_price = 0
            for article in element.findall('article'):
                folder_price += float(article.findtext('article_price'))

            res.append({
                'folder_id': element.get('id'),
                'folder_name': element.findtext('folder_name'),
                'folder_articlecount': element.findtext('folder_articlecount'),
                'folder_price': folder_price,
            })
        return res

    # @returns List of dictionary representing all articles of folder folderId
    def getArticlesInformation(self, folderId):
        res = []
        create_xml_file(BELGAPRESS_PATH)
        xmlTree = ElementTree.parse(_metadatas_path())
        root = xmlTree.getroot()
        folder = None
        for element in root.findall('folder'):
            if element.get('id') == folderId:
                folder = element
        if folder is None:
            return res
        for article in folder.findall('article'):
            article_pdf = 'error'
            article_pdf_error = ''
            article_pdf_path = os.path.join(BELGAPRESS_PATH, folderId, article.get('id') + '.pdf')
            article_nopdf_path = os.path.join(BELGAPRESS_PATH, folderId, article.get('id') + '.nopdf')
            article_error_path = os.path.join(BELGAPRESS_PATH, folderId, article.get('id') + '.error')
            if os.path.exists(article_pdf_path):
                article_pdf = 'oui'
            if os.path.exists(article_nopdf_path):
                article_pdf = 'non'
            if os.path.exists(article_error_path):
                with open(article_error_path, 'r') as error_file:
                    article_pdf_error = error_file.read()
            article_html_path = os.path.join(BELGAPRESS_PATH, folderId, article.get('id') + '.html')
            empty_html = False
            if os.path.exists(article_html_path) and os.path.getsize(article_html_path) == 0:
                empty_html = True

            articleId = article.get('id')
            article_title = ''
            article_html_metadata_path = os.path.join(BELGAPRESS_PATH, folderId, articleId + '.html.metadata')
            if os.path.exists(article_html_metadata_path):
                xmlTree = ElementTree.parse(article_html_metadata_path)
                root = xmlTree.getroot()
                article_title = root.findtext('article_title', '')

            res.append({
                'article_id': articleId,
                'article_title': article.findtext('article_title') and
                article.findtext('article_title') or (article_title and '=! %s !=' % article_title or ''),
                'article_pubid': article.findtext('article_pubid'),
                'article_publication': article.findtext('article_publication'),
                'article_words': article.findtext('article_words'),
                'article_page': article.findtext('article_page'),
                'article_mode': article.findtext('article_mode'),
                'article_date': article.findtext('article_date'),
                'article_price': article.findtext('article_price'),
                'article_pdf': article_pdf,
                'article_pdf_error': article_pdf_error,
                'no_html': empty_html,
            })
        return res

    def _get_article_information(self, folderId, articleId):
        """ """
        create_xml_file(BELGAPRESS_PATH)
        xmlTree = ElementTree.parse(_metadatas_path())
        root = xmlTree.getroot()
        for article in root.iter(tag='article'):
            if article.get('id') == articleId:
                return {
                    'article_id': article.get('id'),
                    'article_title': article.findtext('article_title'),
                    'article_pubid': article.findtext('article_pubid', ''),
                    'article_publication': article.findtext('article_publication', ''),
                    'article_words': article.findtext('article_words', ''),
                    'article_page': article.findtext('article_page', ''),
                    'article_mode': article.findtext('article_mode', ''),
                    'article_date': article.findtext('article_date', ''),
                    'article_price': article.findtext('article_price', ''),
                    'article_abstract': article.findtext('article_abstract', ''),
                    'article_author': article.findtext('article_author', ''),
                }
        return None

    def _read_html(self, pb_folder, folder_id, article_id):
        """HTML of the article, the cleaned one if any."""
        html_path = os.path.join(pb_folder, folder_id, article_id + '.html.clean.html')
        if not os.path.exists(html_path):
            html_path = os.path.join(pb_folder, folder_id, article_id + '.html')
        with open(html_path, 'r', encoding='utf-8') as html_file:
            return html_file.read()

    def _create_article(self, article_id, article_info, pdf_data, html, **overrides):
        """Create the ArticlePayant, publishDate is an ISO datetime, cr_date is a date."""
        fields = dict(
            title=article_info['article_title'],
            description=article_info['article_abstract'],
            cr_classification=[],
            cr_author=article_info['article_author'],
            cr_periodical=article_info['article_publication'],
            cr_words_nb=article_info['article_words'],
            cr_periodical_pp=article_info['article_page'],
            cr_date=datetime.fromisoformat(article_info['article_date']).date(),
            file=pdf_data and NamedBlobFile(pdf_data, filename=article_id + '.pdf') or None,
            cr_html_preview=richtextval(html))
        fields.update(overrides)
        return createContentInContainer(self.context, "ArticlePayant", id=article_id, **fields)

    def upload_article(self, folderId, articleId):
        """ """
        article_info = self._get_article_information(folderId, articleId)
        article_html = self._read_html(BELGAPRESS_PATH, folderId, articleId)
        article_pdf_data = None
        article_pdf = os.path.join(BELGAPRESS_PATH, folderId, articleId + '.pdf')
        if os.path.exists(article_pdf):
            with open(article_pdf, 'rb') as pdf_file:
                article_pdf_data = pdf_file.read()
        return self._create_article(articleId, article_info, article_pdf_data, article_html)

    def merge_and_upload_articles(self,
                                  article_id,
                                  articles_and_folder_ids,
                                  option='htmlpdf',
                                  pb_folder=None):
        """ """
        pb_folder = pb_folder or BELGAPRESS_PATH
        # merging the html content
        article_html = ""
        article_count = 0
        merged_authors = ''
        merged_pages = []
        for item_order, item_article_id, item_folder_id in articles_and_folder_ids:
            item_info = self._get_article_information(item_folder_id, item_article_id)
            # if not first, insert title
            if article_count > 0:
                article_html += '<h1 class="documentFirstHeading">' + item_info['article_title'] + '</h1>'

            # concatenate authors
            if item_info['article_author']:
                if not merged_authors:
                    merged_authors = item_info['article_author']
                elif item_info['article_author'] not in merged_authors:
                    merged_authors += ', %s' % item_info['article_author']

            # concatenate pages
            if item_info['article_page']:
                for page in item_info['article_page'].split(','):
                    if page not in merged_pages:
                        merged_pages.append(page.strip())

            article_html += self._read_html(pb_folder, item_folder_id, item_article_id)
            # if no 'html' in option, we only take the first page
            if not option.startswith('html'):
                break
            article_count += 1

        # merging the pdf content
        article_pdf_data = b''
        if option.endswith('pdf'):
            article_pdf = PdfWriter()
            no_double_check = []
            # read pages are only copied when the merged PDF is written
            pdf_files = []
            for item_order, item_article_id, item_folder_id in articles_and_folder_ids:
                pdf_path = os.path.join(pb_folder, item_folder_id, item_article_id + '.pdf')
                if not os.path.exists(pdf_path):
                    continue
                pdf_file = open(pdf_path, 'rb')
                pdf_file_header = pdf_file.read(10240)
                pdf_file.seek(0, 2)  # end of file
                length = pdf_file.tell()
                jump = (length > 10240 and length - 10240 or length)
                pdf_file.seek(jump)  # 10240 back from end of file
                pdf_file_footer = pdf_file.read()
                pdf_file.seek(0)  # beginning of file
                # we check if we already read this file by comparing beginning and end of files
                if (pdf_file_header, pdf_file_footer) in no_double_check:
                    pdf_file.close()
                    continue
                no_double_check.append((pdf_file_header, pdf_file_footer))
                for page in PdfReader(pdf_file).pages:
                    article_pdf.add_page(page)
                pdf_files.append(pdf_file)
            merged_pdf = BytesIO()
            article_pdf.write(merged_pdf)
            article_pdf_data = merged_pdf.getvalue()
            for pdf_file in pdf_files:
                pdf_file.close()
        else:  # do not group the pdf
            item_order, item_article_id, item_folder_id = articles_and_folder_ids[0]
            pdf_path = os.path.join(pb_folder, item_folder_id, item_article_id + '.pdf')
            if os.path.exists(pdf_path):
                with open(pdf_path, 'rb') as pdf_file:
                    article_pdf_data = pdf_file.read()

        # uploading the article
        item_order, first_article_id, first_folder_id = articles_and_folder_ids[0]
        article_info = self._get_article_information(first_folder_id, first_article_id)
        return self._create_article(
            article_id, article_info, article_pdf_data, article_html,
            cr_author=merged_authors or article_info['article_author'],
            cr_periodical_pp=merged_pages and ','.join(merged_pages) or article_info['article_page'])


class DownloadArticlePDFView(BrowserView):
    """
      This manage functionnality that download a PDF of an article
    """

    def __call__(self, folderId, articleId, large=False):
        """ """
        article_pdf = os.path.join(BELGAPRESS_PATH, folderId, articleId + '.pdf')
        if large:
            article_pdf += '.large'
        if os.path.exists(article_pdf):
            with open(article_pdf, 'rb') as pdf_file:
                content = pdf_file.read()
            self.request.RESPONSE.setHeader("Content-Disposition", "attachment; filename=%s.pdf" % articleId)
            self.request.RESPONSE.setHeader("Content-Type", "application/pdf")
            self.request.RESPONSE.setHeader("Cache-Control", "no-store")
            self.request.RESPONSE.setHeader("Pragma", "no-cache")
            return content
        return 'Pas de PDF'


class DownloadArticleImageView(BrowserView):
    """
      This manage functionnality that download the preview image of an article
    """

    def __call__(self, folderId, articleId, large=False):
        """ """
        img_name = articleId + '_small.jpeg'
        img_path = os.path.join(BELGAPRESS_PATH, folderId, img_name)
        if os.path.exists(img_path):
            with open(img_path, 'rb') as image_file:
                content = image_file.read()
            self.request.RESPONSE.setHeader("Content-Disposition", "attachment; filename=%s" % img_name)
            self.request.RESPONSE.setHeader("Content-Type", "image/jpeg")
            self.request.RESPONSE.setHeader("Cache-Control", "no-store")
            self.request.RESPONSE.setHeader("Pragma", "no-cache")
            return content
        return ''
