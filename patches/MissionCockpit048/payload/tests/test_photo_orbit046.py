"""Interactive camera orbit is display-only and honors image-relative coordinates."""
from pathlib import Path
import unittest
S=Path(__file__).resolve().parents[1]/'static'
class PhotoOrbit046Tests(unittest.TestCase):
 def test_accessible_orbit_controls(self):
  html=(S/'index.html').read_text()
  for tag in ['photo-orbit-left','photo-orbit-right','photo-orbit-reset','photo-orbit-status','photo-world-canvas','photo-overlay-toggle','photo-point-layer']:
   self.assertIn('id="'+tag+'"',html)
  self.assertIn('Drag to orbit',html)
 def test_orbit_is_interactive_with_bounded_tilt(self):
  js=(S/'app.js').read_text()
  for token in ['function orbitPhoto(','function resetPhotoOrbit(','pointerdown','pointermove','pointerup','photo-orbit-left','photo-orbit-right','photo-orbit-reset']:
   self.assertIn(token,js)
  self.assertIn('Math.min(75,Math.max(15,',js)
 def test_position_derivation_keeps_x_and_y(self):
  js=(S/'app.js').read_text()
  chunk=js.split('function drawPhotoIsometric()')[1].split('function drawPhotoWorld()')[0]
  self.assertIn('project3(o.x',chunk)
  self.assertIn('o.y',chunk)
  self.assertNotIn('depth[o.depth]',chunk)
 def test_overlay_does_not_infer_geometry(self):
  js=(S/'app.js').read_text()
  self.assertIn('function drawPhotoOverlay()',js)
  self.assertIn('getBoundingClientRect()',js)
  self.assertIn('naturalWidth',js)
  self.assertIn('naturalHeight',js)
  self.assertIn('photoWorld.objects',js)
  self.assertIn('review_only',js)
 def test_preserves_explicit_nonmetric_disclosure(self):
  html=(S/'index.html').read_text()
  self.assertIn('NOT MEASURED',html)
  self.assertIn('single photo',html.lower())
if __name__=='__main__':unittest.main()
