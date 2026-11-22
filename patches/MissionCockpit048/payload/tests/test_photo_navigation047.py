"""Photo-target walkthrough: strict provenance and human-approved, nonphysical motion."""
import unittest
from cockpit.photo_navigation import PhotoNavigation, InvalidPhotoPlan

SCENE={
    'source':'local_qwen3_vl_single_image',
    'objects':[
        {'id':'sofa','name':'sofa','x':0.7,'y':0.7,'confidence':'medium'},
        {'id':'door','name':'door','x':0.9,'y':0.35,'confidence':'low'},
        {'id':'lamp','name':'lamp','x':None,'y':None,'confidence':'unverified'}
    ], 'geometry_status':'unverified_approximate',
    'real_world_navigation_ready':False
}

class PhotoNavigationTests(unittest.TestCase):
    def setUp(self):
        self.nav=PhotoNavigation()
        self.scene_token=self.nav.set_scene(SCENE)

    def test_requires_a_scene_and_exact_version_token(self):
        missing=PhotoNavigation()
        with self.assertRaises(InvalidPhotoPlan):
            missing.plan('guess',{'x':0.2,'y':0.8},target_id='sofa')
        with self.assertRaises(InvalidPhotoPlan):
            self.nav.plan('stale',{'x':0.2,'y':0.8},target_id='sofa')

    def test_rejects_unlocated_target_and_invalid_coordinates(self):
        with self.assertRaises(InvalidPhotoPlan):
            self.nav.plan(self.scene_token,{'x':0.2,'y':0.9},target_id='lamp')
        for point in ({'x':5,'y':0.5},{'x':0.3,'y':True},{'x':float('nan'),'y':0.2}):
            with self.assertRaises(InvalidPhotoPlan):
                self.nav.plan(self.scene_token,point,target_id='sofa')

    def test_valid_plan_is_explicitly_visual_and_never_executable(self):
        plan=self.nav.plan(self.scene_token,{'x':0.2,'y':0.9},target_id='sofa')
        self.assertFalse(plan['physical_navigation_ready'])
        self.assertFalse(plan['simulator_navigation_ready'])
        self.assertEqual(plan['coordinate_system'],'image_relative_not_metric')
        self.assertEqual(plan['target']['label'],'sofa')
        self.assertEqual(plan['points'][-1],{'x':0.7,'y':0.7})
        self.assertGreater(plan['total_steps'],0)
        self.assertEqual(plan['progress']['completed_steps'],0)

    def test_step_requires_approval_and_rotating_token(self):
        plan=self.nav.plan(self.scene_token,{'x':0.2,'y':0.8},target_id='door')
        with self.assertRaises(InvalidPhotoPlan):
            self.nav.step(plan['progress']['token'],False)
        first=self.nav.step(plan['progress']['token'],True)
        self.assertEqual(first['completed_steps'],1)
        self.assertNotEqual(first['token'],plan['progress']['token'])
        with self.assertRaises(InvalidPhotoPlan):
            self.nav.step(plan['progress']['token'],True)
        for _ in range(plan['total_steps']-1):
            first=self.nav.step(first['token'],True)
        self.assertTrue(first['complete'])
        self.assertEqual(first['position'],plan['points'][-1])
        with self.assertRaises(InvalidPhotoPlan):
            self.nav.step(first['token'],True)

    def test_user_waypoints_and_manual_target_are_not_collision_certified(self):
        plan=self.nav.plan(self.scene_token,{'x':0.1,'y':0.9},target_point={'x':0.85,'y':0.8},
                           waypoints=[{'x':0.3,'y':0.7},{'x':0.65,'y':0.8}])
        self.assertEqual(plan['target']['label'],'Operator-selected image point')
        self.assertIn({'x':0.3,'y':0.7},plan['points'])
        self.assertEqual(plan['route_safety'],'UNKNOWN_TRAVERSABILITY')
        self.assertLessEqual(plan['total_steps'],40)
        self.assertIn('illustrative',plan['disclosure'].lower())

    def test_new_image_invalidates_old_plan_and_approval(self):
        plan=self.nav.plan(self.scene_token,{'x':0.2,'y':0.8},target_id='sofa')
        new_token=self.nav.set_scene(SCENE)
        self.assertNotEqual(self.scene_token,new_token)
        with self.assertRaises(InvalidPhotoPlan):
            self.nav.step(plan['progress']['token'],True)
        with self.assertRaises(InvalidPhotoPlan):
            self.nav.plan(self.scene_token,{'x':0.2,'y':0.8},target_id='sofa')

    def test_reset_clears_route_but_not_uploaded_scene(self):
        self.nav.plan(self.scene_token,{'x':0.2,'y':0.8},target_id='sofa')
        self.nav.reset()
        self.assertIsNone(self.nav.snapshot()['route'])
        again=self.nav.plan(self.scene_token,{'x':0.2,'y':0.8},target_id='sofa')
        self.assertGreater(again['total_steps'],0)

if __name__=='__main__':unittest.main()

# HTTP integration is deliberately a separate test: the photo controller must
# never hand commands to the fully executable MiniGrid demo's MissionControl.
class PhotoHTTPTests(unittest.TestCase):
    def test_plan_and_step_do_not_modify_real_simulator_snapshot(self):
        import json,threading,urllib.request,urllib.error
        from agentstudio.core import FrozenEvidence
        from cockpit.web import make_cockpit_server
        from pathlib import Path
        z=Path(__file__).resolve().parents[1]/'evidence'/'Research038-Final-Results.zip'
        evidence=FrozenEvidence(z)
        server=make_cockpit_server(evidence,'127.0.0.1',0)
        server.photo_navigation.set_scene(SCENE)
        th=threading.Thread(target=server.serve_forever,daemon=True);th.start()
        base='http://127.0.0.1:'+str(server.server_port)
        def get(path):
            with urllib.request.urlopen(base+path,timeout=5) as response:return json.loads(response.read())
        def post(path,data):
            r=urllib.request.Request(base+path,data=json.dumps(data).encode(),
                                     headers={'Content-Type':'application/json'},method='POST')
            with urllib.request.urlopen(r,timeout=5) as response:return json.loads(response.read())
        try:
            before=get('/api/state')
            token=get('/api/photo/navigation/state')['scene_token']
            plan=post('/api/photo/navigation/plan',{'scene_token':token,'start':{'x':.2,'y':.9},'target_id':'sofa'})
            self.assertEqual(plan['route_safety'],'UNKNOWN_TRAVERSABILITY')
            step=post('/api/photo/navigation/step',{'token':plan['progress']['token'],'confirmed':True})
            self.assertEqual(step['completed_steps'],1)
            after=get('/api/state')
            self.assertEqual(before['arena'],after['arena'])
            self.assertEqual(before['metrics'],after['metrics'])
            with self.assertRaises(urllib.error.HTTPError) as ex:
                post('/api/photo/navigation/step',{'token':plan['progress']['token'],'confirmed':True})
            self.assertEqual(ex.exception.code,400)
        finally:
            server.shutdown();server.server_close();th.join(timeout=3)

class PhotoBatchTests(unittest.TestCase):
    def test_batch_requires_consent_and_is_bounded(self):
        nav=PhotoNavigation();scene_token=nav.set_scene(SCENE)
        route=nav.plan(scene_token,{'x':.05,'y':.94},target_id='sofa')
        original=route['progress']['token']
        for amount in (0,13,True,3.5):
            with self.assertRaises(InvalidPhotoPlan):nav.batch(original,True,amount)
        with self.assertRaises(InvalidPhotoPlan):nav.batch(original,False,12)
        p=nav.batch(original,True,12)
        self.assertEqual(p['completed_steps'],min(12,route['total_steps']))
        self.assertNotEqual(p['token'],original)

class PhotoDefaultStartRegression048(unittest.TestCase):
    def test_target_first_can_preview_with_disclosed_default_anchor(self):
        nav=PhotoNavigation();token=nav.set_scene(SCENE)
        route=nav.plan(token,None,target_id='sofa')
        self.assertEqual(route['points'][0],{'x':0.5,'y':0.92})
        self.assertEqual(route['start_origin'],'DEFAULT_IMAGE_BOTTOM_CENTER_VIRTUAL_ONLY')
        self.assertFalse(route['physical_navigation_ready'])
        self.assertEqual(route['route_safety'],'UNKNOWN_TRAVERSABILITY')
        self.assertIsNotNone(route['progress']['token'])

    def test_explicit_click_overrides_default_anchor(self):
        nav=PhotoNavigation();token=nav.set_scene(SCENE)
        route=nav.plan(token,{'x':.18,'y':.9},target_id='door')
        self.assertEqual(route['start_origin'],'OPERATOR_SELECTED_IMAGE_POINT')
        self.assertEqual(route['points'][0],{'x':.18,'y':.9})
