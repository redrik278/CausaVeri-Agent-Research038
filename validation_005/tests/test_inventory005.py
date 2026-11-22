import unittest
import numpy as np
from causaveri_nav.navigation import Tile, EMPTY, KEY, BALL, BOX, WALL, DOOR
from causaveri_nav005.inventory import InventoryBeliefMap, InventoryPlanner
from causaveri_nav005.runner import summarize, paired_bootstrap


def view(front_typ=EMPTY, front_color=0, front_state=0):
    im=np.zeros((7,7,3),dtype=np.uint8)
    im[3,6,0]=10  # self position
    im[3,5,:]=[front_typ,front_color,front_state]
    return im


def map_at_goal(carrying=True):
    m=InventoryBeliefMap()
    m.observe(view(EMPTY),0)
    m.tiles={(0,0):Tile(EMPTY),(1,0):Tile(EMPTY),(0,1):Tile(BOX,0)}
    m._front=Tile(EMPTY)
    m.carrying_key=carrying
    m.held_key_color=2 if carrying else None
    return m


class InventoryTests(unittest.TestCase):
    def test_explicit_drop_when_holding_key_and_target_reachable(self):
        m=map_at_goal()
        self.assertEqual(InventoryPlanner().act(m,'pick up the red box'),
                         (4,'drop_prerequisite_key'))

    def test_confirm_drop_and_continue_to_target(self):
        m=map_at_goal()
        planner=InventoryPlanner()
        m.on_action(4)
        self.assertFalse(m.carrying_key)
        m.observe(view(KEY,2),0)
        self.assertEqual(m.confirmed_drops,1)
        self.assertEqual(m.rejected_drops,0)
        self.assertFalse(m.carrying_key)
        a,reason=planner.act(m,'pick up the red box')
        self.assertNotEqual(a,4)
        self.assertNotEqual(reason,'drop_prerequisite_key')

    def test_failed_drop_restores_inventory(self):
        m=map_at_goal()
        m.on_action(4)
        m.observe(view(EMPTY),0)  # drop did not produce visible key
        self.assertTrue(m.carrying_key)
        self.assertEqual(m.held_key_color,2)
        self.assertEqual(m.rejected_drops,1)
        self.assertEqual(m.confirmed_drops,0)

    def test_no_key_held_never_drops(self):
        m=map_at_goal(False)
        a,_=InventoryPlanner().act(m,'pick up the red box')
        self.assertNotEqual(a,4)

    def test_no_legal_drop_site_is_explicit_deadlock(self):
        m=map_at_goal()
        m.tiles={(0,0):Tile(EMPTY),(1,0):Tile(BOX,0),(-1,0):Tile(WALL),
                 (0,1):Tile(WALL),(0,-1):Tile(WALL)}
        m._front=Tile(BOX,0)
        self.assertEqual(InventoryPlanner().act(m,'pick up the red box'),
                         (6,'deadlock_no_empty_drop_cell'))

    def test_confirm_key_pickup_tracks_color(self):
        m=InventoryBeliefMap()
        m.observe(view(KEY,3),0)
        m.on_action(3)
        self.assertTrue(m.carrying_key)
        self.assertEqual(m.held_key_color,3)
        m.observe(view(EMPTY),0)
        self.assertTrue(m.carrying_key)

    def test_rejected_key_pickup_does_not_invent_inventory(self):
        m=InventoryBeliefMap()
        m.observe(view(KEY,3),0)
        m.on_action(3)
        m.observe(view(KEY,3),0)
        self.assertFalse(m.carrying_key)
        self.assertIsNone(m.held_key_color)

    def test_repeated_failed_pickup_stops(self):
        m=map_at_goal(False)
        m._front=Tile(BOX,0)
        m.tiles[(1,0)]=Tile(BOX,0)
        m.target_pickup_rejections=3
        a,reason=InventoryPlanner().act(m,'pick up the red box')
        self.assertEqual((a,reason),(6,'deadlock_repeated_failed_pickup'))

    def test_trapped_key_drop_no_internal_state_needed(self):
        m=map_at_goal()
        m._front=Tile(DOOR,2,0)
        m.tiles={(0,0):Tile(EMPTY),(1,0):Tile(DOOR,2,0),(2,0):Tile(BOX,0)}
        action,reason=InventoryPlanner().act(m,'pick up the red box')
        self.assertNotEqual(action,4)
        self.assertTrue(reason.startswith('deadlock_') or reason.startswith('explore_') or reason.startswith('navigate_'))

    def test_paired_summary_comparator(self):
        rows=[]
        for i in range(12):
            for policy in ('prerequisite_map','inventory_map'):
                rows.append({'environment':'T','seed':i,'policy':policy,
                  'success':int(i%2==0),'steps':20,'blocked_forward':0,'deadlock':0,
                  'truncated':0})
        s=summarize(rows)
        self.assertEqual(len(s),2)
        ci=paired_bootstrap(rows,base='prerequisite_map',test='inventory_map')
        self.assertEqual(ci[0]['success_difference'],0)

if __name__=='__main__':unittest.main()
