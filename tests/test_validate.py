import copy, os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
from validate import validate

GOOD = {
    'format': 2,
    'version': '2.0.0',
    'nodes': [
        {'id': 'a-one', 'type': 'author', 'label': '甲', 'original': 'One', 'country': 'US', 'countryNote': '生於德國', 'countryNoteEn': 'born in Germany', 'years': '1900–1980',
         'source': ['https://example.org/a']},
        {'id': 'a-two', 'type': 'author', 'label': '乙'},
        {'id': 'b-one', 'type': 'book', 'label': '書', 'year': 1950, 'lang': 'en', 'source': ['https://example.org/b']},
        {'id': 't-one', 'type': 'theme', 'label': '題', 'original': 'Theme'},
        {'id': 'm-one', 'type': 'motif', 'label': '母', 'original': 'Motif', 'question': '?'},
        {'id': 'f-one', 'type': 'field', 'label': '域', 'original': 'Field', 'level': 'broad'},
        {'id': 'aw-one', 'type': 'award', 'label': '獎'},
    ],
    'edges': [
        {'type': 'wrote', 'source': 'a-one', 'target': 'b-one'},
        {'type': 'theme', 'source': 'b-one', 'target': 't-one'},
        {'type': 'motif', 'source': 't-one', 'target': 'm-one'},
        {'type': 'field', 'source': 'b-one', 'target': 'f-one'},
        {'type': 'award', 'source': 'b-one', 'target': 'aw-one', 'note': '1951', 'ref': 'https://example.org/prize'},
        {'type': 'influence', 'source': 'a-one', 'target': 'a-two', 'note': '乙說過受甲影響。', 'how': ['own-account'],
         'aspect': ['style'], 'ref': ['https://example.org/i']},
    ],
}


class ValidateTest(unittest.TestCase):
    def problems(self, change, forbidden=None):
        data = copy.deepcopy(GOOD)
        change(data)
        return validate(data, forbidden)

    def assertRefused(self, change, expect, forbidden=None):
        found = self.problems(change, forbidden)
        self.assertTrue(any(expect in line for line in found), found)

    def test_good_data_passes(self):
        self.assertEqual(validate(GOOD), [])

    def test_format_and_version_are_required(self):
        self.assertRefused(lambda d: d.pop('version'), 'top level must be an object')
        self.assertRefused(lambda d: d.pop('format'), 'top level must be an object')
        self.assertRefused(lambda d: d.update(extra=1), 'top level must be an object')
        for value in (1, 3, '2', True, None):
            self.assertRefused(lambda d: d.update(format=value), 'format must be 2')
        for value in ('v1.0.0', '1.0', 1, '1.0.0-beta', ''):
            self.assertRefused(lambda d: d.update(version=value), 'version must be three numbers')

    def test_a_format_written_as_a_fraction_is_refused(self):
        self.assertRefused(lambda d: d.update(format=2.0), 'format must be 2')

    def test_malformed_lists_are_reported_not_crashed_on(self):
        self.assertRefused(lambda d: d.update(nodes=['a-one']), '"nodes" must be a list of objects')
        self.assertRefused(lambda d: d.update(edges={}), '"edges" must be a list of objects')
        self.assertRefused(lambda d: d['edges'][0].update(source=['a-one']), 'source and target must be node ids')

    def test_english_question_is_allowed(self):
        self.assertEqual(self.problems(lambda d: d['nodes'][4].update(questionEn='Why?')), [])

    def test_node_without_any_line_is_refused(self):
        self.assertRefused(lambda d: d['nodes'].append({'id': 'a-translator', 'type': 'author', 'label': '譯者'}),
                           'node a-translator: no line connects to it')

    def test_writer_and_book_can_carry_an_introduction(self):
        def add(d):
            d['nodes'][0].update(bio='寫小說的人。', bioEn='A novelist.', wiki='https://zh.wikipedia.org/wiki/甲')
            d['nodes'][2].update(intro='一本書。', introEn='A book.')
        self.assertEqual(self.problems(add), [])

    def test_an_introduction_on_the_wrong_kind_of_node_is_refused(self):
        self.assertRefused(lambda d: d['nodes'][2].update(bio='寫小說的人。'), 'fields not allowed')
        self.assertRefused(lambda d: d['nodes'][0].update(intro='一本書。'), 'fields not allowed')

    def test_an_empty_introduction_is_refused(self):
        self.assertRefused(lambda d: d['nodes'][0].update(bio=' '), 'bio must be text')
        self.assertRefused(lambda d: d['nodes'][2].update(intro=['一本書。']), 'intro must be text')

    def test_wiki_must_be_a_wikipedia_article(self):
        for bad in ('https://example.org/wiki/One', 'http://zh.wikipedia.org/wiki/甲', 'https://zh.wikipedia.org/', 'javascript:alert(1)', 7,
                    'https://zh.wikipedia.org/wiki/ ', 'https://zh.wikipedia.org/wiki/?', 'https://zh.wikipedia.org/wiki/甲 see also'):
            self.assertRefused(lambda d: d['nodes'][0].update(wiki=bad), 'wiki must be a Wikipedia article')

    def test_search_result_page_is_not_a_source(self):
        for url in ('https://search.books.com.tw/search/query/key/x/cat/BKA', 'https://www.google.com/search?q=x'):
            self.assertRefused(lambda d: d['nodes'][2].update(source=[url]), 'page of search results')

    def test_library_record_under_a_search_host_is_a_source(self):
        self.assertEqual(self.problems(lambda d: d['nodes'][2].update(source=['https://search.worldcat.org/title/32391431'])), [])

    def test_personal_fields_on_a_book_are_refused(self):
        for field, value in (('status', '讀完'), ('rating', 4.5), ('isbn', '9780000000002'), ('readLang', '中文'),
                             ('finished', '2026-01-01'), ('notes', 'x'), ('rec', 'x'), ('byClaude', True),
                             ('loadEst', {'brain': '高'}), ('diff', {}), ('series', 'S'), ('hide', True)):
            self.assertRefused(lambda d: d['nodes'][2].update({field: value}), 'not allowed in public data: ' + field)

    def test_personal_node_and_edge_types_are_refused(self):
        self.assertRefused(lambda d: d['nodes'].append({'id': 'd-1950', 'type': 'decade', 'label': 'x'}), 'not public')
        self.assertRefused(lambda d: d['edges'].append({'type': 'pair', 'source': 'b-one', 'target': 'b-one'}), 'not public')
        self.assertRefused(lambda d: d['edges'].append({'type': 'translated', 'source': 'a-two', 'target': 'b-one'}), 'not public')

    def test_notes_on_plain_edges_are_refused(self):
        self.assertRefused(lambda d: d['edges'][1].update({'note': 'my thought'}), 'not allowed in public data: note')

    def test_forbidden_text_is_refused_whatever_the_case(self):
        change = lambda d: d['edges'][5].update({'note': '這是 Reader 的版本'})
        self.assertEqual(self.problems(change), [])
        self.assertRefused(change, 'forbidden text', forbidden='reader')

    def test_links_into_personal_accounts_are_refused(self):
        for url in ('https://www.goodreads.com/user/show/123', 'https://www.goodreads.com/review/list/123',
                    'https://www.kobo.com/tw/zh/library', 'https://claude.ai/artifact/abc', 'https://www.notion.so/x'):
            self.assertRefused(lambda d: d['nodes'][2].update({'source': [url]}), 'personal account')

    def test_public_goodreads_pages_are_fine(self):
        ok = ['https://www.goodreads.com/book/show/5470.1984', 'https://www.goodreads.com/questions/1']
        self.assertEqual(self.problems(lambda d: d['nodes'][2].update({'source': ok})), [])

    def test_email_addresses_are_refused(self):
        self.assertRefused(lambda d: d['edges'][5].update({'note': 'ask someone@example.com'}), 'e-mail')

    def test_duplicate_and_malformed_ids_are_refused(self):
        self.assertRefused(lambda d: d['nodes'].append(dict(d['nodes'][0])), 'duplicate id')
        self.assertRefused(lambda d: d['nodes'].append({'id': 'a one', 'type': 'author', 'label': 'x'}), 'letters, digits')
        self.assertRefused(lambda d: d['nodes'].append({'id': 'x-one', 'type': 'author', 'label': 'x'}), 'must start with a-')

    def test_edges_must_join_existing_nodes_the_right_way_round(self):
        self.assertRefused(lambda d: d['edges'].append({'type': 'wrote', 'source': 'a-one', 'target': 'b-gone'}), 'is not a node')
        self.assertRefused(lambda d: d['edges'].append({'type': 'wrote', 'source': 'b-one', 'target': 'a-two'}), 'must run from')
        self.assertRefused(lambda d: d['edges'].append(dict(d['edges'][0])), 'duplicate edge')

    def test_lineage_lines_need_a_note_and_known_words(self):
        self.assertRefused(lambda d: d['edges'][5].pop('note'), 'needs a note')
        self.assertRefused(lambda d: d['edges'][5].update({'how': ['聽說']}), 'how must be')
        self.assertRefused(lambda d: d['edges'][5].update({'aspect': 'style'}), 'aspect must be')

    def test_words_where_codes_belong_are_refused(self):
        self.assertRefused(lambda d: d['nodes'][2].update(lang='英文'), 'lang must be a code')
        self.assertRefused(lambda d: d['nodes'][2].update(lang='EN'), 'lang must be a code')
        self.assertRefused(lambda d: d['nodes'][0].update(country='美國'), 'country must be a code')
        self.assertRefused(lambda d: d['nodes'][0].update(country='usa'), 'country must be a code')
        self.assertRefused(lambda d: d['nodes'][0].update(country=None), 'country must be a code')
        self.assertRefused(lambda d: d['nodes'][5].update(level='大類'), 'level must be one of')
        self.assertRefused(lambda d: d['edges'][5].update(how=['自述']), 'how must be')
        for value in ('US\n', 'en\n'):
            self.assertRefused(lambda d: d['nodes'][0].update(country=value), 'country must be a code')
        self.assertRefused(lambda d: d['nodes'][2].update(lang='en\n'), 'lang must be a code')

    def test_the_note_on_a_country_comes_in_both_languages_as_text(self):
        self.assertRefused(lambda d: d['nodes'][0].pop('countryNote'), 'go together')
        self.assertRefused(lambda d: d['nodes'][0].pop('countryNoteEn'), 'go together')
        self.assertRefused(lambda d: d['nodes'][0].update(countryNote=5), 'go together')
        self.assertRefused(lambda d: d['nodes'][0].update(countryNoteEn=' '), 'go together')

    def test_values_of_the_wrong_shape_are_reported_not_crashed_on(self):
        self.assertRefused(lambda d: d['nodes'][5].update(level=['broad']), 'level must be one of')
        self.assertRefused(lambda d: d['nodes'][5].update(type=['field']), 'is not public')
        self.assertRefused(lambda d: d['edges'][5].update(how=[['own-account']]), 'how must be')
        self.assertRefused(lambda d: d['edges'][5].update(type=['influence']), 'type is not public')
        self.assertEqual(self.problems(lambda d: d['nodes'][0].update(country='x-ancient-rome')), [])
        self.assertEqual(self.problems(lambda d: d['nodes'][2].update(lang='grc')), [])

    def test_links_and_years_must_be_well_formed(self):
        self.assertRefused(lambda d: d['nodes'][2].update({'year': '1950'}), 'whole number')
        self.assertRefused(lambda d: d['nodes'][2].update({'source': ['ftp://x']}), 'source must be')
        self.assertRefused(lambda d: d['edges'][5].update({'ref': ['see the book']}), 'ref must be')

    def test_top_level_shape(self):
        self.assertEqual(len(validate({'nodes': []})), 1)
        self.assertEqual(len(validate({'nodes': [], 'edges': [], 'state': []})), 1)


if __name__ == '__main__':
    unittest.main()
