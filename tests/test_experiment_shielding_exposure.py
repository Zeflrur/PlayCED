# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
import json
import os
import subprocess
import time
import unittest

from tests._kernel_test_util import has_node, run_node_script

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@unittest.skipUnless(has_node(), "Node.js not installed")
class TestShieldingExposure(unittest.TestCase):
    def run_js(self, body):
        return run_node_script("const E = require(require('path').join(process.cwd(),'experiments/shielding/exposure'));\n" + body)

    def test_point_shadow_measure_and_wrap(self):
        self.run_js(r'''
          const disc = (x,y,r) => ({coords:[x,y],params:{r}});
          const one = [disc(4,0,1)];
          assert(Math.abs(E.openFractionFromPoint(one,[0,0]) - (1-Math.asin(1/4)/Math.PI)) < 1e-12);
          const wrap = [disc(Math.cos(0.1)*1, Math.sin(0.1)*1, Math.sin(0.3))];
          const blocked = E.blockedIntervalsFromPoint(wrap,[0,0]);
          assert.strictEqual(blocked.length,2);
          assert(Math.abs(blocked[0][0]-0) < 1e-12 && Math.abs(blocked[0][1]-0.4) < 1e-12);
          assert(Math.abs(blocked[1][0]-(2*Math.PI-0.2)) < 1e-12 && Math.abs(blocked[1][1]-2*Math.PI) < 1e-12);
          const open = E.openIntervalsFromPoint(wrap,[0,0]);
          assert.strictEqual(open.length,1);
          assert(Math.abs(open[0][0]-0.4) < 1e-12 && Math.abs(open[0][1]-(2*Math.PI-0.2)) < 1e-12);
          const gapWrap = E.openIntervalsFromPoint([disc(-2,0,0.5)],[0,0]);
          assert.strictEqual(gapWrap.length,2);
          assert(gapWrap[0][0] === 0 && gapWrap[1][1] === 2*Math.PI);
        ''')

    def test_touching_shadows_merge_and_tangent_edge_policy(self):
        self.run_js(r'''
          const disc = (x,y,r) => ({coords:[x,y],params:{r}});
          const h = 0.25, d = 2, r = d*Math.sin(h), c = 2.5;
          const touching = [disc(d*Math.cos(c),d*Math.sin(c),r), disc(d*Math.cos(c+2*h),d*Math.sin(c+2*h),r)];
          const blocked = E.blockedIntervalsFromPoint(touching,[0,0]);
          assert.strictEqual(blocked.length,1);
          const inside = () => E.blockedIntervalsFromPoint([disc(1-1e-6,0,1)],[0,0]);
          assert.throws(inside, e => e instanceof RangeError && e.message === 'SOURCE_INSIDE_UNIT');
          for (const d0 of [1, 1*(1-1e-12), 1*(1+1e-12)]) {
            const arcs = E.blockedIntervalsFromPoint([disc(d0,0,1)],[0,0]);
            const width = arcs.reduce((s,a)=>s+a[1]-a[0],0);
            assert(Number.isFinite(width)); assert(Math.abs(width-Math.PI)<1e-12);
          }
        ''')

    def test_track_lattice_and_chord(self):
        self.run_js(r'''
          const units=[];
          for(let k=-5;k<=5;k++) for(let j=-6;j<=6;j++) units.push({coords:[2.5*j,2.5*k],params:{r:1}});
          const t=E.trackTransmission(units,0,12.5);
          assert(Math.abs(t.T-0.2)<1e-9);
          assert.strictEqual(E.chordLength(2,2),0);
          assert(Math.abs(E.chordLength(2,1)-2*Math.sqrt(3))<1e-12);
        ''')

    def test_seeded_point_fraction_against_360_rays(self):
        # Each open interval can gain or lose less than one ray, so the sampler may differ by up to intervals / rays.
        self.run_js(r'''
          let seed=91731; const rand=()=>{seed=(seed*1664525+1013904223)>>>0;return seed/4294967296;};
          const rays=360, layouts=200; let signed=0;
          for(let k=0;k<layouts;k++){
            const units=[]; for(let i=0;i<24;i++){const a=rand()*2*Math.PI,d=2+rand()*8,r=0.1+rand()*0.45;units.push({coords:[d*Math.cos(a),d*Math.sin(a)],params:{r}});}
            const exact=E.openFractionFromPoint(units,[0,0]), limit=E.openIntervalsFromPoint(units,[0,0]).length/rays; let clear=0;
            for(let i=0;i<rays;i++){const a=2*Math.PI*i/rays;let hit=false;for(const u of units){const cross=Math.abs(u.coords[0]*Math.sin(a)-u.coords[1]*Math.cos(a));const dot=u.coords[0]*Math.cos(a)+u.coords[1]*Math.sin(a);if(dot>0&&cross<=u.params.r){hit=true;break;}}if(!hit)clear++;}
            const error=exact-clear/rays; signed+=error;
            assert(Math.abs(error)<=limit+1e-12, 'layout '+k+' error '+error+' limit '+limit);
          }
          // The errors have no preferred direction, so their mean must stay inside the brief's 0.25 points.
          assert(Math.abs(signed/layouts)<=0.0025, 'mean error '+signed/layouts);
        ''')

    def test_sampled_720_angle_runtime_and_fill_anchor(self):
        started = time.perf_counter()
        out = self.run_js(r'''
          (async()=>{
            const fs=require('fs'),vm=require('vm'),path=require('path');
            const src=fs.readFileSync(path.join(process.cwd(),'core/fdip_kernel.js'),'utf8');
            const m=src.match(/\/\/ ==== KERNEL v0\.4 BEGIN ====\n([\s\S]*?)\n\/\/ ==== KERNEL v0\.4 END ====/);
            const sandbox={window:{FDIP:{}},console,Math,Promise,setTimeout,clearTimeout};vm.runInNewContext(m[1],sandbox);
            const K=sandbox.window.FDIP.kernel;
            const config={targetN:0,maxSteps:4000,legacy:{R:100,r0:6,mode:'tangent',bounded:true,topSeedCheck:true,stepDown:false,rExpr:'r_step * sqrt(n + offset)',tExpr:'n * tau / (phi ** 2) + offset * tau',rStep:12,offset:0}};
            const res=await K.runPipeline({solverMode:'fill',stack:'legacy',container:K.containerFor('circle',100,null),config}).result;
            const a=res.attempts.find(x=>x.index===res.winner.winnerId), units=a.units;
            assert.strictEqual(units.length,184); assert(units.every(u=>u.params.r===6));
            const zeroT=E.trackTransmission(units,0,100).T;
            const t0=Date.now(), s=E.sweepTracks(units,100,720).summary, sampleMs=Date.now()-t0;
            const t1=Date.now(), exact=E.worstTrackExact(units,100), exactMs=Date.now()-t1;
            console.log(JSON.stringify({sample:s,exact,sampleMs,exactMs,zeroT}));
          })().catch(e=>{console.error(e);process.exit(1)});
        ''')
        elapsed = time.perf_counter() - started
        data = json.loads(out.strip().splitlines()[-1])
        s, exact = data['sample'], data['exact']
        self.assertEqual(s['nAngles'], 720)
        self.assertLessEqual(abs(data['zeroT']*100-0.09), 0.01)
        self.assertLessEqual(abs(s['mean']*100-2.00), 0.01)
        self.assertLessEqual(abs(s['worstT']*100-4.9025), 0.01)
        self.assertLessEqual(abs(s['worstThetaDeg']-42.25), 0.01)
        self.assertLessEqual(abs(s['widestGapAtWorst']-6.76), 0.01)
        self.assertLessEqual(abs(exact['T']*100-4.9233), 0.001)
        self.assertLessEqual(abs(exact['thetaDeg']-42.1085), 0.01)
        print('Task A wall time %.3fs; 720-angle sample %sms; exact tier %sms; pieces=%s operations=%s' %
              (elapsed, data['sampleMs'], data['exactMs'], exact['pieces'], exact['operations']))

    def test_exact_worst_track_window_edges_and_interior_minimum(self):
        self.run_js(r'''
          const disc = {coords:[6,8],params:{r:1}};
          const result = E.worstTrackExact([disc],10);
          assert(Math.abs(result.T-0.95)<1e-12, JSON.stringify(result));
        ''')

    def test_exact_solver_budget_refuses_with_estimate(self):
        self.run_js(r'''
          const units = [{coords:[6,8],params:{r:1}}];
          assert.throws(() => E.worstTrackExact(units,10,{maxOperations:1}),
            e => e instanceof RangeError && e.message.includes('OPERATION_BUDGET_EXCEEDED') && /estimate=\d+/.test(e.message));
        ''')

    def test_long_calculation_warns_before_it_runs(self):
        self.run_js(r'''
          const units=[]; for(let i=0;i<6;i++) units.push({coords:[3*i-8,i],params:{r:1}});
          const quiet=E.worstTrackExact(units,10); assert.strictEqual(quiet.warning,null);
          const seen=[], loud=E.worstTrackExact(units,10,{warnOperations:1,onWarning:m=>seen.push(m)});
          assert.strictEqual(seen.length,1); assert.strictEqual(loud.warning,seen[0]);
          assert(/^LONG_CALCULATION discs=6 estimate=\d+ operations/.test(seen[0]));
          assert.strictEqual(loud.T,quiet.T); assert.strictEqual(loud.operations,quiet.operations);
          assert.throws(()=>E.worstTrackExact(units,10,{warnOperations:0}),/BAD_OPERATION_BUDGET/);
        ''')

    def test_exact_tier_properties(self):
        self.run_js(r'''
          let seed=112358; const rand=()=>{seed=(seed*1664525+1013904223)>>>0;return seed/4294967296;};
          const layout=()=>Array.from({length:7},()=>{const a=rand()*2*Math.PI,d=2+rand()*7,r=0.1+rand()*0.4;return {coords:[d*Math.cos(a),d*Math.sin(a)],params:{r}};});
          for(let k=0;k<50;k++){
            const u=layout(), sampled=E.sweepTracks(u,10,360).summary.worstT, exact=E.worstTrackExact(u,10);
            assert(exact.T+1e-12>=sampled);
          }
          for(let k=0;k<50;k++){
            const u=layout();
            for(let j=0;j<300;j++){
              const t=rand()*Math.PI, m=E.coveredLengthModelAt(u,t,10), model=m.c0+m.A*Math.cos(t)+m.B*Math.sin(t);
              const direct=2*10*(1-E.trackTransmission(u,t,10).T);
              assert(Math.abs(model-direct)<1e-9);
            }
          }
          const lattice=[];for(let k=-5;k<=5;k++)for(let j=-6;j<=6;j++)lattice.push({coords:[2.5*j,2.5*k],params:{r:1}});
          assert(E.worstTrackExact(lattice,12.5).T+1e-12>=0.2);
          const one=[{coords:[0,3],params:{r:1}}], ex=E.worstTrackExact(one,10);
          assert(Math.abs(ex.T-(1-2/20))<1e-12);
        ''')

    def test_formula_ranking_cli_is_deterministic(self):
        command = ['node', os.path.join(ROOT, 'experiments/shielding/rank_formulas.js'), '--angles', '36', '--json']
        first = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=True, timeout=60).stdout
        second = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=True, timeout=60).stdout
        self.assertEqual(first, second)
        result = json.loads(first)
        self.assertEqual(len(result['rows']), 4)
        self.assertIn('toy geometric model, not a shielding prediction', result['notice'])
        self.assertTrue(all('exactWorstT' in row and 'sampledWorstT' in row and 'sampledMeanT' in row and 'sampledWidestGapAtSampledWorst' in row for row in result['rows']))
        self.assertEqual([row['exactWorstT'] for row in result['rows']], sorted(row['exactWorstT'] for row in result['rows']))

if __name__ == '__main__':
    unittest.main()
