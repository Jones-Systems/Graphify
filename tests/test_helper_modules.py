"""Standalone helpers that no other module imports: identity, middleware, ER gates, SCIP converter, embeddings,
snapshots."""
from contextlib import redirect_stderr, redirect_stdout
import base64
import io
import json
import os
from pathlib import Path
import random
import sqlite3
import sys
import tempfile
import threading
import types
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tooling'))
import identity
import mcp_middleware as middleware
import scip_convert
import snapshots

try:
    import numpy
except ImportError:
    numpy = None


class MiddlewareTests(unittest.TestCase):
    def test_pages_cover_hits_sharing_score_and_node_id_in_any_source_order(self):
        order = random.Random(1)
        hits = [dict(score=.5, node_id='x', chunk=i) for i in range(5)] + [dict(score=.9, node_id='a', chunk=5)]
        for size in (1, 2, 4, 9):
            seen, cursor = [], None
            for _ in range(len(hits) + 1):
                page = middleware.cap_results(order.sample(hits, len(hits)), max_nodes=size, cursor=cursor)
                seen += [hit['chunk'] for hit in page['items']]
                cursor = page['next_cursor']
                if cursor is None:
                    break
            self.assertEqual(sorted(seen), list(range(6)), size)
            self.assertEqual(seen[0], 5)

    def test_malformed_cursor_is_value_error(self):
        for raw in ('1', 'null', '[null,"x","y"]', '[1]', '[' * 100000):
            with self.subTest(raw[:9]), self.assertRaises(ValueError):
                middleware.decode_cursor(base64.urlsafe_b64encode(raw.encode()).decode())

    def test_concurrent_spills_of_one_payload(self):
        barrier, replace, errors = threading.Barrier(2), os.replace, []

        def together(source, target):
            barrier.wait(10)  # both writers finish their temporary file first
            replace(source, target)

        def spill():
            try:
                result = middleware.artifact_spill(dict(text='y' * 9000))
                self.assertEqual(os.path.getsize(result['path']), result['bytes'])
            except Exception as error:
                errors.append(repr(error))

        with tempfile.TemporaryDirectory() as directory, patch.object(middleware, 'SPILL_DIR', directory), \
                patch.object(middleware.os, 'replace', together):
            threads = [threading.Thread(target=spill) for _ in range(2)]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join()
            self.assertEqual((errors, len(os.listdir(directory))), ([], 1))


class IdentityTests(unittest.TestCase):
    def test_second_writer_gets_the_first_writers_id(self):
        curie = 'c:a.py#a-file'
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'identity.sqlite'
            other = identity.connect(path)
            first = []

            class Racing(sqlite3.Connection):
                def execute(self, sql, *args):
                    cursor = super().execute(sql, *args)
                    if not first:  # the other writer lands between lookup and insert
                        row = cursor.fetchone()
                        first.append(identity.intern_pk(other, curie))
                        return types.SimpleNamespace(fetchone=lambda: row)
                    return cursor

            racing = sqlite3.connect(path, factory=Racing)
            self.assertEqual(identity.intern_pk(racing, curie), first[0])
            self.assertFalse(racing.in_transaction)
            racing.close()
            other.close()

    def test_hash_in_relpath_round_trips(self):
        for relpath in ('docs/C#/x.md', 'a\nb.md', 'a.py'):
            parts = identity.decompose(identity.mint('c', relpath, 'file'))
            self.assertEqual((parts['corpus'], parts['relpath'], parts['kind']), ('c', relpath, 'file'))


class ScipConvertTests(unittest.TestCase):
    def test_relationship_flags_make_resolvable_links(self):
        relationships = [dict(symbol='B#', is_implementation=True, is_reference=True),
                         dict(symbol='Ext#', is_type_definition=True), dict(symbol='C#', is_reference=True),
                         dict(symbol='local 3', is_reference=True)]
        index = dict(documents=[dict(relative_path='a.py', symbols=[dict(symbol='A#', relationships=relationships)],
                                     occurrences=[dict(symbol='A#', symbol_roles=1)])])
        graph, _ = scip_convert.convert(index, '.')
        self.assertEqual([(x['target'], x['kind']) for x in graph['links']],
                         [('B#', 'implements'), ('C#', 'ref'), ('Ext#', 'type-def')])
        self.assertEqual({x['id'] for x in graph['nodes']}, {'A#', 'B#', 'C#', 'Ext#'})

    def test_relationship_without_a_known_flag_adds_nothing(self):
        for relationship in (dict(symbol='B#'), dict(symbol='B#', is_definition=True)):
            index = dict(documents=[dict(relative_path='a.py', symbols=[
                dict(symbol='A#', relationships=[relationship])])])
            graph, _ = scip_convert.convert(index, '.')
            self.assertEqual((graph['nodes'], graph['links']), ([], []))

    def test_converting_nothing_fails_without_output(self):
        with tempfile.TemporaryDirectory() as directory:
            index, output = Path(directory) / 'index.json', Path(directory) / 'graph.json'
            for documents in ([], [dict(relativePath='a.py', occurrences=[dict(symbol='A#', symbolRoles=1)])]):
                index.write_text(json.dumps(dict(documents=documents)))
                with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                    self.assertEqual(scip_convert.main([str(index), str(output), '--root', directory]), 1)
                self.assertFalse(output.exists())


class SnapshotTests(unittest.TestCase):
    ROWS = [dict(id='a'), dict(id='b', label='B', tags=['x']), dict(id='c', source_file='c.py')]

    def tables(self, refused):
        """Rows handed to pyarrow, whose from_pylist takes its columns from the first row."""
        calls = []

        class Table:
            @staticmethod
            def from_pylist(rows):
                calls.append(rows)
                if len(calls) <= refused:
                    raise pyarrow.ArrowInvalid('nested clash')
                return [{name: row.get(name) for name in rows[0]} for row in rows]

        pyarrow = types.ModuleType('pyarrow')
        pyarrow.Table = Table
        pyarrow.ArrowInvalid = type('ArrowInvalid', (ValueError,), {})
        pyarrow.ArrowTypeError = type('ArrowTypeError', (TypeError,), {})
        with patch.dict(sys.modules, dict(pyarrow=pyarrow)):
            return snapshots._table(self.ROWS)

    def test_attributes_absent_from_the_first_row_are_kept(self):
        for refused, tags in ((0, ['x']), (1, '["x"]')):  # as given, then flattened
            self.assertEqual(self.tables(refused), [
                dict(id='a', label=None, tags=None, source_file=None),
                dict(id='b', label='B', tags=tags, source_file=None),
                dict(id='c', label=None, tags=None, source_file='c.py')])


@unittest.skipUnless(numpy, 'numpy unavailable')
class NumericTests(unittest.TestCase):
    def test_bootstrap_gate_rejects_undefined_evidence(self):
        import er_gates
        self.assertIs(er_gates.paired_cluster_bootstrap([-.5] * 20 + [float('nan')])['reject'], True)
        self.assertIs(er_gates.paired_cluster_bootstrap([.1] * 20)['reject'], False)

    def test_clerical_sample_spans_both_edges(self):
        import er_gates
        for size, count in ((300, 2), (1000, 150), (151, 150)):
            items = er_gates.stratified_clerical_sample(dict(b=range(size)), count)['bands']['b']['items']
            self.assertEqual((items[0], items[-1], len(set(items))), (0, size - 1, count))
        self.assertEqual(er_gates.stratified_clerical_sample(dict(b=range(9)), 0)['bands']['b']['items'], [])

    def test_failed_model_load_can_be_retried(self):
        import embeddings
        registered, failing = [], [True]

        class TextEmbedding:  # fastembed refuses to register one model twice
            def __init__(self, **options):
                if failing:
                    raise OSError('download failed')

            @classmethod
            def list_supported_models(cls):
                return [dict(model=name) for name in registered]

            @classmethod
            def add_custom_model(cls, model, **options):
                if model in registered:
                    raise ValueError('already registered')
                registered.append(model)

        description = types.ModuleType('fastembed.common.model_description')
        description.ModelSource, description.PoolingType = dict, types.SimpleNamespace(CLS='cls')
        package = types.ModuleType('fastembed')
        package.TextEmbedding = TextEmbedding
        stubs = {'fastembed': package, 'fastembed.common': types.ModuleType('fastembed.common'),
                 'fastembed.common.model_description': description}
        with patch.dict(sys.modules, stubs), patch.object(embeddings, '_model', None), \
                patch.object(embeddings, 'ram_available_mib', return_value=embeddings.FLOOR_MIB), \
                redirect_stdout(io.StringIO()):
            with self.assertRaisesRegex(OSError, 'download failed'):
                embeddings._ensure_model()
            failing.clear()
            self.assertIsInstance(embeddings._ensure_model(), TextEmbedding)


if __name__ == '__main__':
    unittest.main()
