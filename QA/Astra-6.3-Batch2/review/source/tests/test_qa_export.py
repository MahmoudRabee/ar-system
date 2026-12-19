"""Negative controls for the only public QA export supported by this tool."""
import json
from pathlib import Path
import tempfile
import unittest
from qa_export import export, validate


class ExportTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.src = self.base / 'input.json'
        self.dest = self.base / 'review'
        self.raw = {f'G{i:02}': {'ok':True, 'checks':{'a':True}, 'notes':'private fixture'} for i in range(1,22)}
        self.raw['errors'] = []

    def write(self):
        self.src.write_text(json.dumps(self.raw), encoding='utf8')
        export([self.src], self.dest)

    def test_allow_only_typed_results(self):
        self.raw['G01']['ok'] = False
        self.write()
        self.assertEqual(json.loads((self.dest/'summary.json').read_bytes())['G01'], False)
        self.assertNotIn('private', (self.dest/'summary.json').read_text())
        validate(self.dest)

    def test_unexpected_file_even_inside_nested_directory(self):
        self.write()
        (self.dest/'data').mkdir()
        (self.dest/'data'/'backup.arbak').write_text("synthetic")
        with self.assertRaises(ValueError):
            validate(self.dest)

    def test_incomplete_results(self):
        del self.raw['G20']
        with self.assertRaises(ValueError):
            self.write()

    def test_unexpected_values(self):
        self.raw['G01']['ok'] = 'private fixture'
        with self.assertRaises(ValueError):
            self.write()

    def test_page_error(self):
        self.raw['errors'] = ['synthetic']
        with self.assertRaises(ValueError):
            self.write()

    def test_false_success(self):
        self.raw['G02']['checks']['a'] = False
        with self.assertRaises(ValueError):
            self.write()

    def test_duplicate_shard(self):
        self.write()
        with self.assertRaises(ValueError):
            export([self.src,self.src], self.base/'another')

    def test_overwrite(self):
        self.write()
        with self.assertRaises(FileExistsError):
            self.write()


if __name__ == '__main__':
    unittest.main()
