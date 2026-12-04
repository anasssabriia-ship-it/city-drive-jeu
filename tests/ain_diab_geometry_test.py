import json
import sys
import unittest
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/corniche_elargie'))
from geometry import dash_spans, lane_curb, entrance_samples, wall_miters, stitch_wall_seams, road_boundaries


class CornicheGeometry(unittest.TestCase):
    def test_dashes_keep_three_metres_across_chunks_and_negative_phases(self):
        for boundaries in ([-16,-7,2,4,9,398,400,402,409],list(range(-16,410,2))):
            painted=[]
            for a,b in zip(boundaries,boundaries[1:]):
                painted.extend((a+t0*(b-a),a+t1*(b-a)) for t0,t1 in dash_spans(a,b))
            for cycle in range(-2,50):
                lo,hi=cycle*8,cycle*8+3
                length=sum(max(0,min(b,hi)-max(a,lo)) for a,b in painted)
                self.assertAlmostEqual(length,3)
            self.assertTrue(all((a+1e-6)%8<3 and (b-1e-6)%8<3 for a,b in painted))

    def test_entry_matches_all_three_edges_and_preserves_roundabout(self):
        p=json.loads((ROOT/'tools/corniche_elargie/route_plan.json').read_text())
        samples=json.loads((ROOT/'tools/corniche_elargie/entree_megarama.json').read_text())['samples']
        new=entrance_samples(samples,p);i=p['start'];point=np.array(p['p'][i]);normal=np.array(p['n'][i])
        for key,offset in [('sea',-p['sea_curb'][i]),('land',p['curb'][i]+p['widen']),('side',p['curb'][i]+p['widen']+p['sidewalk'][i])]:
            np.testing.assert_allclose(new[0][key],point+normal*offset,atol=1e-10)
            np.testing.assert_array_equal(new[-1][key],samples[-1][key])

    def test_side_street_flare_does_not_push_through_lanes_sideways(self):
        curb=np.array([5.]*12+[14.]*8+[5.]*12)
        gaps=np.array([False]*12+[True]*8+[False]*12)
        np.testing.assert_allclose(lane_curb(curb,gaps),5)
        p=json.loads((ROOT/'tools/corniche_elargie/route_plan.json').read_text())
        self.assertTrue(np.all(lane_curb(p['curb'],p['gap'])<=np.array(p['curb'])+1e-8))

    def test_val_anfa_offset_boundaries_do_not_fold_backwards(self):
        p=json.loads((ROOT/'tools/corniche_elargie/route_plan.json').read_text())
        sea,land,side,repairs=road_boundaries(p)
        self.assertEqual(len(repairs),1)
        self.assertTrue(1370<repairs[0]['start']<1390)
        direction=np.diff(p['p'],axis=0)
        for edge in (sea,land,side):
            forward=np.sum(np.diff(edge,axis=0)*direction,axis=1)[p['start']:p['end']]
            self.assertGreaterEqual(float(forward.min()),-1e-7)
        for i in (p['start'],p['end']):
            np.testing.assert_allclose(land[i],np.array(p['p'][i])+np.array(p['n'][i])*(p['curb'][i]+p['widen']))

    def test_wall_thickness_is_constant_at_real_corners(self):
        lines=json.loads((ROOT/'tools/corniche_elargie/mur_plan_net.json').read_text())['lines']
        for line in lines:
            p,m=wall_miters(line);d=np.diff(p,axis=0);d/=np.linalg.norm(d,axis=1)[:,None]
            normal=np.c_[-d[:,1],d[:,0]]
            np.testing.assert_allclose(np.sum(m[:-1]*normal,axis=1),1,atol=1e-8)
            np.testing.assert_allclose(np.sum(m[1:]*normal,axis=1),1,atol=1e-8)
        p,m=wall_miters([[0,0],[0,0],[4,0],[4,4]])
        self.assertTrue(np.isfinite(m).all())
        np.testing.assert_allclose(m[1],[-1,1])

    def test_only_sampling_seams_are_closed_not_original_accesses(self):
        fragmented=[[[0,0],[2,0]],[[2.5,0],[4,0]]]
        merged,repairs=stitch_wall_seams(fragmented,[[[0,0],[4,0]]])
        self.assertEqual(len(merged),1);self.assertEqual(len(repairs),1)
        separate,repairs=stitch_wall_seams(fragmented,fragmented)
        self.assertEqual(len(separate),2);self.assertEqual(repairs,[])
        lines=json.loads((ROOT/'tools/corniche_elargie/mur_plan_net.json').read_text())['lines']
        source=json.loads((ROOT/'tools/corniche_elargie/mur_plan_cut.json').read_text())['lines']
        merged,repairs=stitch_wall_seams(lines,source)
        self.assertEqual(len(repairs),1)
        self.assertTrue(.49 < repairs[0]['gap'] < .51)


if __name__=='__main__':unittest.main()
