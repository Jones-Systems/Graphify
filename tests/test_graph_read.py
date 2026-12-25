from contextlib import contextmanager, redirect_stdout
import io
import json
from pathlib import Path
import random
import sys
import tarfile
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tooling'))
import graph_read as reader
HEAD='a'*40
REPO='Owner/Repo'
@contextmanager
def store(graph=None,mutate=None,validation=None):
    with tempfile.TemporaryDirectory(prefix='graphify-fixture-') as directory:
        root=Path(directory);(root/'archives').mkdir()
        graph=graph or dict(built_at_commit=HEAD,directed=True,nodes=[dict(id='a',label='Ambiguous'),dict(id='b',label='Ambiguous'),dict(id='c')],links=[dict(source='a',target='b',key=0,relation='calls',provenance='ast'),dict(source='a',target='b',key=1,relation='documents',provenance='semantic'),dict(source='b',target='c',key=0)])
        content={'enriched/graph.json':json.dumps(graph).encode(),'enriched/validation.json':b'{"coverage_meaning":"Partial fixture","structural_parser_errors":1,"structural_warnings_present":true,"semantic_coverage":"complete_assigned_input_review","runtime_qualification":"not_assessed"}'}
        if validation:content['enriched/validation.json']=json.dumps(validation).encode()
        content['enriched/hashes.json']=json.dumps({n.split('/')[-1]:reader.digest(v) for n,v in content.items()}).encode()
        content['archive-manifest.json']=json.dumps(dict(schema='portable-graph-archive/v1',source=dict(repository=REPO,head=HEAD),files={n:reader.digest(v) for n,v in content.items()})).encode()
        if mutate:mutate(content)
        archive=root/'archives'/'repo.tar.gz'
        with tarfile.open(archive,'w:gz') as t:
            for name,data in content.items():
                m=tarfile.TarInfo(name);m.size=len(data);t.addfile(m,io.BytesIO(data))
        c=dict(schema=reader.CATALOG_SCHEMA,status='complete',archive_directory='archives',archives=[dict(source=dict(repository=REPO,head=HEAD),archive=archive.name,sha256=reader.digest(archive.read_bytes()),bytes=archive.stat().st_size)],empty_repositories=[dict(repository='Owner/Empty',status='empty_repository')])
        path=root/'download-catalog.json';path.write_text(json.dumps(c));yield root,path,c

def query(path,*args):return reader.query(reader.parser().parse_args(['--catalog',str(path),'--repo',REPO,*args]))

class GraphReadTests(unittest.TestCase):
    def test_list_and_no_writes(self):
        with store() as (root,path,c):
            before={p.relative_to(root):p.stat().st_mtime_ns for p in root.rglob('*')}
            self.assertEqual(len(query(path,'list')['results']),2);query(path,'node','--id','a')
            self.assertEqual(before,{p.relative_to(root):p.stat().st_mtime_ns for p in root.rglob('*')})
    def test_search_absent_and_freshness(self):
        with store() as (_,path,c):
            self.assertEqual(len(query(path,'search','--text','Ambiguous')['results']),2)
            self.assertEqual(query(path,'node','--id','missing')['status'],'node_absent')
            self.assertEqual(query(path,'node','--id','a')['freshness']['status'],'unknown')
            self.assertEqual(query(path,'--source-head',HEAD,'node','--id','a')['freshness']['status'],'head_matches_cleanliness_unknown')
            self.assertEqual(query(path,'--source-head',HEAD,'--source-dirty','true','node','--id','a')['freshness']['status'],'head_matches_dirty_reported')
            self.assertEqual(query(path,'--source-head','b'*40,'node','--id','a')['freshness']['status'],'head_mismatch')
    def test_search_scans_late_nodes_and_reports_coverage(self):
        with store() as (_,path,c):
            r=query(path,'--max-explored','1','search','--text','c')
            self.assertEqual([n['id'] for n in r['results']],['c'])
            self.assertIsNone(r['truncation_reason'])
            self.assertEqual(r['validation_coverage']['structural_parser_errors'],1)
            self.assertTrue(r['validation_coverage']['structural_warnings_present'])
            self.assertEqual(r['validation_coverage']['runtime_qualification'],'not_assessed')
            self.assertIsNone(r['validation_coverage']['covered_files'])
            self.assertEqual(r['validation_coverage']['exclusions'],'not_reported')
    def test_duplicate_and_nonregular_archive_members(self):
        with store() as (root,path,c):
            archive=root/'archives'/'repo.tar.gz'
            for duplicate in (True,False):
                with tarfile.open(archive,'w:gz') as t:
                    m=tarfile.TarInfo('enriched/graph.json');m.size=2;t.addfile(m,io.BytesIO(b'{}'))
                    m=tarfile.TarInfo('enriched/graph.json' if duplicate else 'linked')
                    if duplicate:
                        m.size=2;t.addfile(m,io.BytesIO(b'{}'))
                    else:
                        m.type=tarfile.SYMTYPE;m.linkname='enriched/graph.json';t.addfile(m)
                c['archives'][0].update(sha256=reader.digest(archive.read_bytes()),bytes=archive.stat().st_size);path.write_text(json.dumps(c))
                with self.assertRaises(reader.StoreError):query(path,'node','--id','a')
    def test_parallel_directed_reverse_and_path(self):
        with store() as (_,path,c):
            self.assertEqual([x['edge']['key'] for x in query(path,'neighbors','--id','b','--direction','in')['results']],[0,1])
            self.assertEqual(len(query(path,'path','--from-id','a','--to-id','c')['results'][0]['hops'][0]['relationships']),2)
            self.assertEqual(query(path,'path','--from-id','c','--to-id','a')['status'],'no_path')
    def test_neighbors_lists_each_edge_once(self):
        links=[dict(source=s,target=t,key=k) for k,(s,t) in enumerate(['ab','ab','bc','ca','aa'])]
        with store(graph=dict(built_at_commit=HEAD,directed=True,nodes=[dict(id=n) for n in 'abc'],links=links)) as (_,path,c):
            r=query(path,'neighbors','--id','a','--depth','2')
            self.assertEqual(sorted(x['edge']['key'] for x in r['results']),[0,1,2,3,4])
            self.assertEqual(r['explored_relationships'],10)
            self.assertIsNone(query(path,'--limit','5','neighbors','--id','a','--depth','2')['truncation_reason'])
    def test_limits(self):
        with store() as (_,path,c):
            self.assertEqual(query(path,'path','--from-id','a','--to-id','c','--max-hops','1')['status'],'no_path_within_hop_limit')
            self.assertEqual(query(path,'--max-explored','1','path','--from-id','a','--to-id','c')['status'],'exploration_exhausted')
            self.assertEqual(query(path,'--limit','1','neighbors','--id','a')['truncation_reason'],'record_limit')
    def test_budget_all_fields(self):
        r=reader.envelope();r.update(results=[dict(field='ü'*10000)],validation_coverage={'meaning':'x'*10000},hints=['x'*10000],repository='x'*10000)
        raw=reader.bounded_output(r,2048);self.assertLessEqual(len(raw.encode()),2048);self.assertEqual(json.loads(raw)['truncation_reason'],'byte_budget')
    def test_long_coverage_does_not_displace_results(self):
        refs=[dict(source_file=f'pkg/module_{i:04d}.py',type='imports',target='os',line=1) for i in range(1000)]
        with store(validation=dict(unresolved_references=refs,limitations=['x'*2000],status='partial')) as (_,path,c):
            out=io.StringIO()
            with redirect_stdout(out):self.assertEqual(reader.main(['--catalog',str(path),'--repo',REPO,'node','--id','a']),0)
            r=json.loads(out.getvalue());coverage=r['validation_coverage']
            self.assertLessEqual(len(out.getvalue()),32768);self.assertEqual([n['id'] for n in r['results']],['a']);self.assertIsNone(r['truncation_reason'])
            self.assertEqual(coverage['unresolved_references'],dict(status='omitted_for_byte_budget',count=1000))
            self.assertEqual((coverage['limitations'],coverage['status']),(['x'*2000],'partial'))
            self.assertIn('unresolved_references',r['hints'][-1]);self.assertNotIn('limitations',r['hints'][-1])
    def test_coverage_reduction_order_and_shapes(self):
        def bounded(coverage,results,budget=32768):
            r=reader.envelope();r.update(results=results,validation_coverage=coverage);return json.loads(reader.bounded_output(r,budget))
        cross=dict(count=250,references=[dict(target='t'*400)]*100,truncated=True,followed=False)
        r=bounded(dict(cross_slice_references=cross,unresolved_references=['u'*90]*20,limitations=['x'*9000]),[dict(id='a')])
        self.assertEqual(r['validation_coverage'],dict(cross_slice_references=dict(cross,references=[]),unresolved_references=['u'*90]*20,limitations=['x'*9000]))
        # Limitations go last, but they do not displace every result either.
        r=bounded(dict(unresolved_references=['u'*90]*20,limitations=['x'*4000]*10,status='partial'),[dict(id='a')])
        omitted=dict(status='omitted_for_byte_budget')
        self.assertEqual((r['results'],r['validation_coverage']),([dict(id='a')],dict(unresolved_references=dict(omitted,count=20),limitations=dict(omitted,count=10),status='partial')))
        # So does short coverage when the only result would otherwise be dropped.
        r=bounded(dict(unresolved_references=['u'*90]*20),[dict(id='y'*30800)])
        self.assertEqual((len(r['results']),r['truncation_reason'],r['validation_coverage']),(1,None,dict(unresolved_references=dict(omitted,count=20))))
        # Large results give way before coverage of ordinary size does.
        coverage=dict(unresolved_references=['u'*90]*20,limitations=['x'*2000])
        r=bounded(coverage,[dict(id='y'*4000)]*20)
        self.assertEqual((r['validation_coverage'],r['truncation_reason'],len(r['hints'])),(coverage,'byte_budget',1))
    def test_budget_keeps_the_longest_prefix_that_fits(self):
        rnd=random.Random(1)
        for _ in range(200):
            r=reader.envelope();r.update(truncation_reason=rnd.choice([None,'record_limit','exploration_limit']),validation_coverage={k:['ü'*rnd.randint(0,60)]*rnd.randint(0,40) for k in ('unresolved_references','limitations','exclusions')},results=[dict(id='x'*rnd.randint(1,300)) for _ in range(rnd.randint(0,30))])
            before=json.loads(reader.serialize(r));budget=rnd.randint(2048,9000);whole=reader.serialize(r).decode()+'\n';raw=reader.bounded_output(r,budget);after=json.loads(raw)
            self.assertLessEqual(len(raw),budget);kept=len(after['results']);self.assertEqual(after['results'],before['results'][:kept])
            if len(whole)<=budget:self.assertEqual(raw,whole)
            if kept==len(before['results']):self.assertEqual(after['truncation_reason'],before['truncation_reason'])
            else:
                self.assertEqual(after['truncation_reason'],'byte_budget')
                self.assertGreater(len(reader.serialize(dict(after,results=before['results'][:kept+1])))+1,budget)
    def test_catalog_hash_identity_and_filename_rejection(self):
        with store() as (_,path,c):
            with self.assertRaises(reader.StoreError):reader.load_catalog(path,'0'*64)
            for key,value in [('archive','../repo.tar.gz'),('sha256',None)]:
                old=c['archives'][0][key];c['archives'][0][key]=value;path.write_text(json.dumps(c))
                with self.assertRaises(reader.StoreError):reader.load_catalog(path)
                c['archives'][0][key]=old
            c['archives'][0]['source']['head']='';path.write_text(json.dumps(c))
            with self.assertRaises(reader.StoreError):reader.load_catalog(path)
    def test_symlink_components_rejected(self):
        with store() as (root,path,c):
            link=root/'linked';link.symlink_to(root/'archives',target_is_directory=True)
            with self.assertRaises(OSError):
                with reader.open_nofollow(link/'repo.tar.gz'):pass
            archive=root/'archives'/'repo.tar.gz';archive.rename(root/'real.tar.gz');archive.symlink_to(root/'real.tar.gz')
            with self.assertRaises(OSError):query(path,'node','--id','a')
    def test_changed_descriptor_and_corruption(self):
        with store() as (root,path,c):
            with self.assertRaises(reader.StoreError):
                with reader.verified_archive(path,c['archives'][0]):
                    with (root/'archives'/'repo.tar.gz').open('ab') as f:f.write(b'x')
            with self.assertRaises(reader.StoreError):query(path,'node','--id','a')
    def test_missing_hash_member_and_wrong_manifest_identity(self):
        for mutate in (lambda x:x.pop('enriched/hashes.json'),lambda x:x.__setitem__('enriched/graph.json',b'{}'),lambda x:x.__setitem__('archive-manifest.json',json.dumps(dict(schema='portable-graph-archive/v1',source=dict(repository='Wrong/Repo',head=HEAD),files={})).encode())):
            with store(mutate=mutate) as (_,path,c):
                with self.assertRaises(reader.StoreError):query(path,'node','--id','a')
    def test_malformed_endpoints_duplicate_nodes_and_hyperedges(self):
        for graph in (dict(built_at_commit=HEAD,directed=True,nodes=[dict(id='a')],links=[dict(source='a',target='missing')]),dict(built_at_commit=HEAD,directed=True,nodes=[dict(id='a'),dict(id='a')],links=[]),dict(built_at_commit=HEAD,directed=True,nodes=[],links=[],hyperedges=[dict(nodes=['missing'])])):
            with store(graph=graph) as (_,path,c):
                with self.assertRaises(reader.StoreError):query(path,'node','--id','a')
if __name__=='__main__':unittest.main()
