# -*- coding: utf-8 -*-

from cedes.core.utils import normalize_searched_text

import unittest


class TestUtils(unittest.TestCase):

    def test_normalize_searched_text(self):
        # normalized like the SearchableText of resources (accents, case, plural)
        self.assertEqual(normalize_searched_text('Entrepreneurs tordez'), 'entrepreneur tordez')
        # the ending '*' searches words starting with the last one
        self.assertEqual(normalize_searched_text('*Entrepreneurs idées*'), 'entrepreneur idee*')
