"""Regression: photo-derived approximate spatial illustration never becomes simulator geometry."""
import re, unittest
from pathlib import Path
STATIC=Path(__file__).resolve().parents[1]/'static'
class PhotoIsometric045Tests(unittest.TestCase):
 def test_photo_has_both_isometric_and_semantic_modes(self):
  html=(STATIC/'index.html').read_text(encoding='utf-8')
  visual=html.split('id="page-visual"')[1].split('id="page-steward"')[0]
  self.assertIn('id="photo-layout-iso"',visual)
  self.assertIn('id="photo-layout-lanes"',visual)
  self.assertIn('id="photo-layout-note"',visual)
  self.assertIn('id="world-mode-sim"',visual)
 def test_photomap_geometry_uses_only_reported_coordinates(self):
  js=(STATIC/'app.js').read_text(encoding='utf-8')
  self.assertIn('function drawPhotoIsometric()',js)
  self.assertIn('function setPhotoLayout(mode)',js)
  self.assertIn('Number.isFinite(o.x)&&Number.isFinite(o.y)',js)
  self.assertIn('No measured walls, routes or object dimensions',js)
  self.assertIn("drawPhotoIsometric()",js)
 def test_photo_controls_are_independent_of_simulator(self):
  js=(STATIC/'app.js').read_text(encoding='utf-8')
  self.assertIn("$('photo-layout-iso').addEventListener",js)
  self.assertIn("$('photo-layout-lanes').addEventListener",js)
  self.assertIn("worldMode==='sim'",js)
  self.assertIn("const result=await api('/api/photo/world-model'",js)
  self.assertIn('review_only',js)
 def test_disclosure_is_explicit_about_visual_convention(self):
  html=(STATIC/'index.html').read_text(encoding='utf-8')
  self.assertIn('2.5D illustration',html)
  self.assertIn('not measured floor geometry',html)
 def test_existing_simulator_paths_intact(self):
  js=(STATIC/'app.js').read_text(encoding='utf-8')
  self.assertIn("drawMap(state.arena,'visual-map')",js)
  self.assertIn('function drawMap(',js)
if __name__=='__main__':unittest.main()
