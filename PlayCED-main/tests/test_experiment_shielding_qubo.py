# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
import json
import math
import os
import random
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, 'experiments', 'shielding', 'qubo_shadow.js')
NOTICE = 'toy geometric model, not a shielding prediction'


def node_json(body, payload=None):
    if shutil.which('node') is None:
        raise unittest.SkipTest('Node.js is not installed')
    source = "const Q=require(" + json.dumps(SCRIPT) + ");\nconst input=" + json.dumps(payload) + ";\n" + body
    with tempfile.NamedTemporaryFile('w', suffix='.js', encoding='utf-8', delete=False) as f:
        f.write(source)
        path = f.name
    try:
        proc = subprocess.run(['node', path], cwd=ROOT, text=True, capture_output=True, timeout=30)
        if proc.returncode:
            raise AssertionError(f'Node exited {proc.returncode}: {proc.stderr}\n{proc.stdout}')
        return json.loads(proc.stdout)
    finally:
        os.unlink(path)


class ShieldingQuboTests(unittest.TestCase):
    def test_problem_shape_and_sorted_upper_triangle(self):
        got = node_json("const b=Q.buildProblem(input.candidates,input.source,input.k); console.log(JSON.stringify(b.problem));",
                        {'source': [0, 0], 'k': 2, 'candidates': [
                            {'coords': [10, 0], 'params': {'r': 2}},
                            {'coords': [0, 12], 'params': {'r': 3}},
                            {'coords': [-14, 0], 'params': {'r': 2}}]})
        self.assertEqual(got['schemaVersion'], 1)
        self.assertEqual(len(got['variables']), 3)
        q = got['quadratic']
        self.assertTrue(all(i < j for i, j in zip(q['rows'], q['cols'])))
        self.assertEqual(list(zip(q['rows'], q['cols'])), sorted(zip(q['rows'], q['cols'])))
        self.assertIsNone(got['hashes'])

    def test_qubo_energy_matches_stated_objective_for_feasible_bits(self):
        got = node_json("const b=Q.buildProblem(input.candidates,input.source,input.k); const x=[1,0,1]; console.log(JSON.stringify({e:Q.quboEnergy(b.problem,x), a:b.single, o:b.overlaps, P:b.penalty}));",
                        {'source': [0, 0], 'k': 2, 'candidates': [
                            {'coords': [10, 0], 'params': {'r': 2}},
                            {'coords': [0, 12], 'params': {'r': 3}},
                            {'coords': [-14, 0], 'params': {'r': 2}}]})
        expected = -got['a'][0] - got['a'][2] + got['o'][0][2]
        self.assertAlmostEqual(got['e'], expected, places=10)

    def test_every_unconstrained_qubo_optimum_has_exact_cardinality(self):
        result = node_json("const b=Q.buildProblem(input.candidates,input.source,input.k); let best=Infinity, states=[]; for(let mask=0;mask<(1<<input.candidates.length);mask++){const x=input.candidates.map((_,i)=>(mask>>i)&1);const e=Q.quboEnergy(b.problem,x);if(e<best-1e-12){best=e;states=[x];}else if(Math.abs(e-best)<=1e-12)states.push(x);} console.log(JSON.stringify({P:b.penalty,best,states}));",
            {'source': [0, 0], 'k': 2, 'candidates': [
                {'coords': [20, 0], 'params': {'r': 8}},
                {'coords': [20.00001, 0.00001], 'params': {'r': 8}},
                {'coords': [20.00002, -0.00001], 'params': {'r': 8}},
                {'coords': [0, 25], 'params': {'r': 7}},
                {'coords': [-28, 0], 'params': {'r': 6}}]})
        self.assertTrue(result['P'] > 0)
        self.assertTrue(result['states'])
        self.assertTrue(all(sum(bits) == 2 for bits in result['states']))

    def test_near_duplicate_candidates_need_full_overlap_penalty_bound(self):
        result = node_json("const b=Q.buildProblem(input.candidates,input.source,input.k); const P=Math.max(...b.single)+1e-9; const weak={...b.problem,linear:b.single.map(v=>-v+P*(1-2*input.k)),offset:P*input.k*input.k,quadratic:{...b.problem.quadratic,values:b.overlaps.flatMap((row,i)=>row.slice(i+1).map(v=>v+2*P))}}; let best=Infinity,states=[]; for(let mask=0;mask<(1<<input.candidates.length);mask++){const x=input.candidates.map((_,i)=>(mask>>i)&1);const e=Q.quboEnergy(weak,x);if(e<best-1e-10){best=e;states=[x];}else if(Math.abs(e-best)<=1e-10)states.push(x);} console.log(JSON.stringify({P,fullP:b.penalty,states}));",
            {'source': [0, 0], 'k': 10, 'candidates': [
                {'coords': [20 + i * 1e-7, i * 1e-7], 'params': {'r': 5}} for i in range(12)]})
        self.assertLess(result['P'], result['fullP'])
        self.assertTrue(any(sum(bits) != 10 for bits in result['states']))

    def test_bonferroni_surrogate_never_exceeds_exact_union_on_200_sets(self):
        result = node_json("let worst=0; for(let s=0;s<200;s++){const input=Q.seededInstance(9000+s,12,4);const b=Q.buildProblem(input.candidates,input.source,input.k);for(let mask=0;mask<(1<<12);mask+=17){const ids=input.candidates.map((_,i)=>i).filter(i=>(mask>>i)&1);let surrogate=ids.reduce((v,i)=>v+b.single[i],0);for(let a=0;a<ids.length;a++)for(let c=a+1;c<ids.length;c++)surrogate-=b.overlaps[ids[a]][ids[c]];const exact=Q.unionMeasure(ids.map(i=>b.shadows[i]));worst=Math.max(worst,surrogate-exact);if(surrogate>exact+1e-12)throw Error('BONFERRONI_VIOLATION');}} console.log(JSON.stringify({worst}));")
        self.assertLessEqual(result['worst'], 1e-12)

    def test_exact_and_greedy_results_use_exact_union(self):
        result = node_json("const b=Q.buildProblem(input.candidates,input.source,input.k);const e=Q.exactBest(b.shadows,input.k),s=Q.surrogateBest(b,input.k),g=Q.greedyBest(b.shadows,input.k);console.log(JSON.stringify({e,s,g}));",
            {'source': [0, 0], 'k': 2, 'candidates': [
                {'coords': [10, 0], 'params': {'r': 3}}, {'coords': [0, 12], 'params': {'r': 4}},
                {'coords': [-13, 0], 'params': {'r': 3}}, {'coords': [0, -15], 'params': {'r': 5}}]})
        self.assertEqual(len(result['e']['indices']), 2)
        self.assertEqual(len(result['s']['indices']), 2)
        self.assertEqual(len(result['g']['indices']), 2)
        self.assertLessEqual(result['s']['coverage'], result['e']['coverage'] + 1e-12)
        self.assertLessEqual(result['g']['coverage'], result['e']['coverage'] + 1e-12)

    def test_seeded_30_instance_report_is_byte_deterministic(self):
        if shutil.which('node') is None:
            self.skipTest('Node.js is not installed')
        cmd = ['node', SCRIPT, '--report', '73', '--json']
        a = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True, check=True, timeout=60).stdout
        b = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True, check=True, timeout=60).stdout
        self.assertEqual(a, b)
        report = json.loads(a)
        self.assertEqual(report['instances'], 30)
        self.assertEqual(report['notice'], NOTICE)
        self.assertEqual(report['label'], 'opaque discs (transmission tau = 0); ratios use exact union coverage / exact brute-force optimum')
        self.assertEqual(report['table']['exact'], {'mean': 1, 'min': 1})

    def test_invalid_source_inside_candidate_is_rejected(self):
        result = node_json("let code='';try{Q.shadowIntervals(input.candidate,[0,0]);}catch(e){code=e.message;}console.log(JSON.stringify({code}));",
            {'candidate': {'coords': [1, 0], 'params': {'r': 2}}})
        self.assertEqual(result['code'], 'SOURCE_INSIDE_UNIT')

    def test_problem_flag_prints_a_bare_problem_even_above_20_candidates(self):
        if shutil.which('node') is None:
            self.skipTest('Node.js is not installed')
        data = {'source': [0, 0], 'k': 3, 'candidates': [
            {'coords': [20 + i, i % 5], 'params': {'r': 2}} for i in range(25)]}
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'in.json')
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(data, f)
            run = subprocess.run(['node', SCRIPT, path, '--problem'], cwd=ROOT, text=True,
                                 capture_output=True, check=True, timeout=60)
        problem = json.loads(run.stdout)
        self.assertEqual(problem['schemaVersion'], 1)
        self.assertEqual(len(problem['variables']), 25)
        self.assertIn('quadratic', problem)
        self.assertNotIn('notice', problem)
        self.assertEqual(run.stderr.strip(), NOTICE)

    def run_cli(self, *args):
        if shutil.which('node') is None:
            self.skipTest('Node.js is not installed')
        return subprocess.run(['node', SCRIPT, *args], cwd=ROOT, text=True, capture_output=True, timeout=60)

    def test_text_and_single_file_outputs_carry_the_notice(self):
        self.assertEqual(self.run_cli('--report', '3').stdout.splitlines()[0], NOTICE)
        data = {'source': [0, 0], 'k': 1, 'candidates': [
            {'coords': [20, 0], 'params': {'r': 2}}, {'coords': [0, 20], 'params': {'r': 3}}]}
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'in.json')
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(data, f)
            self.assertEqual(json.loads(self.run_cli(path).stdout)['notice'], NOTICE)
            self.assertEqual(self.run_cli('--problem', path).stdout, self.run_cli(path, '--problem').stdout)

    def test_arguments_work_alone_and_bad_ones_are_refused(self):
        default = self.run_cli('--json')
        self.assertEqual(default.returncode, 0, default.stderr)
        self.assertEqual(json.loads(default.stdout)['seed'], 1)
        self.assertEqual(self.run_cli('--report', '--json').stdout, default.stdout)
        for args, message in ((('--report', 'abc'), 'BAD_SEED'), (('--report', '1.5'), 'BAD_SEED'),
                              (('--report', '4294967296'), 'BAD_SEED'), (('--problem',), 'needs an input file'),
                              (('--nope',), 'UNKNOWN_OPTION'), (('a.json', 'b.json'), 'TOO_MANY_ARGUMENTS')):
            bad = self.run_cli(*args)
            self.assertEqual(bad.returncode, 2, args)
            self.assertIn(message, bad.stderr)
            self.assertEqual(bad.stdout, '')


if __name__ == '__main__':
    unittest.main()
