import io
import plistlib
import unittest
from collections import OrderedDict

from yaplon import reader


class TestReaderSort(unittest.TestCase):
    def test_json_preserves_array_order_and_sorts_nested_objects(self):
        source = '[{"z": 2, "a": [[{"y": 1, "b": 0}]]}, null, false, 1]'
        result = reader.json(io.StringIO(source), sort=True)

        self.assertIsInstance(result[0], OrderedDict)
        self.assertEqual(list(result[0]), ["a", "z"])
        self.assertEqual(list(result[0]["a"][0][0]), ["b", "y"])
        self.assertEqual(result[1:], [None, False, 1])

    def test_json_objects_inside_arrays(self):
        source = '{"items": [{"z": 1, "a": 2}]}'
        for sort, expected in [(False, ["z", "a"]), (True, ["a", "z"])]:
            with self.subTest(sort=sort):
                result = reader.json(io.StringIO(source), sort=sort)
                self.assertEqual(list(result["items"][0]), expected)

    def test_csv_sorts_fields_without_reordering_rows(self):
        rows = reader.csv(io.StringIO("b,a\n4,3\n2,1\n"), sort=True)
        self.assertEqual(
            [list(row.items()) for row in rows],
            [[("a", "3"), ("b", "4")], [("a", "1"), ("b", "2")]],
        )

    def test_csv_without_headers_preserves_column_order(self):
        rows = reader.csv(io.StringIO("4,3\n2,1\n"), header=False, sort=True)
        self.assertEqual(rows, [["4", "3"], ["2", "1"]])

    def test_keyed_csv_sorts_rows_and_fields(self):
        rows = reader.csv(io.StringIO("id,b,a\ny,4,3\nx,2,1\n"), key=1, sort=True)
        self.assertEqual(list(rows), ["x", "y"])
        self.assertEqual(list(rows["x"].items()), [("a", "1"), ("b", "2")])

    def test_plist_array(self):
        data = plistlib.dumps([{"z": 1, "a": 2}], sort_keys=False)
        result = reader.plist(io.BytesIO(data), sort=True)
        self.assertEqual(list(result[0]), ["a", "z"])

    def test_yaml_sequence(self):
        result = reader.yaml(io.StringIO("- b: 1\n  a: 2\n"), sort=True)
        self.assertEqual(list(result[0]), ["a", "b"])

    def test_yaml_incomparable_keys_keep_their_order(self):
        source = "items: [{1: a, b: {z: 1, a: 2}}]"
        item = reader.yaml(io.StringIO(source), sort=True)["items"][0]
        self.assertEqual(list(item), [1, "b"])
        self.assertEqual(list(item["b"]), ["a", "z"])

    def test_yaml_sequence_aliases(self):
        source = "items: [&entry {z: 1, a: 2}, *entry]\nloop: &loop [*loop]"
        result = reader.yaml(io.StringIO(source), sort=True)
        first, second = result["items"]
        self.assertIs(first, second)
        self.assertEqual(list(first), ["a", "z"])
        self.assertIs(result["loop"][0], result["loop"])

    def test_deep_json_arrays(self):
        source = '{"k":' + "[" * 600 + '{"z": 1, "a": 2}' + "]" * 600 + "}"
        item = reader.json(io.StringIO(source), sort=True)["k"]
        for _ in range(600):
            item = item[0]
        self.assertEqual(list(item), ["a", "z"])

    def test_yaml_pair_entries_share_sorted_values(self):
        for tag in ("!!pairs", "!!omap"):
            with self.subTest(tag=tag):
                source = f"entry: &e {{z: 1, a: 2}}\nitems: {tag} [{{item: *e}}]"
                result = reader.yaml(io.StringIO(source), sort=True)
                pair = result["items"][0]
                self.assertIsInstance(pair, tuple)
                self.assertIs(pair[1], result["entry"])
                self.assertEqual(list(pair[1]), ["a", "z"])

    def test_yaml_nan_key_preserves_mapping_order(self):
        source = "items: [{.nan: a, 2: b, 1: c}]"
        item = reader.yaml(io.StringIO(source), sort=True)["items"][0]
        self.assertEqual(list(item.values()), ["a", "b", "c"])
