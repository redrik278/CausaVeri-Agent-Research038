"""Regression tests: image upload must be discoverable, map must appear in Visual Copilot."""
import unittest
from pathlib import Path

STATIC=Path(__file__).resolve().parents[1]/'static'

class VisualWorkspace041Tests(unittest.TestCase):
 def test_upload_not_hidden_and_preview_present(self):
  html=(STATIC/'index.html').read_text(encoding='utf-8')
  visual=html.split('id="page-visual"')[1].split('id="page-steward"')[0]
  self.assertIn('id="visual-file"',visual)
  self.assertIn('id="visual-preview"',visual)
  self.assertIn('id="upload-row"',visual)
  self.assertNotIn('id="upload-row" class="upload-row" hidden',visual)

 def test_spatial_map_is_present_on_visual_page(self):
  html=(STATIC/'index.html').read_text(encoding='utf-8')
  visual=html.split('id="page-visual"')[1].split('id="page-steward"')[0]
  self.assertIn('SPATIAL MAP / WORLD MODEL',visual)
  self.assertIn('id="visual-map"',visual)
  self.assertIn('id="visual-map-top"',visual)
  self.assertIn('id="visual-map-iso"',visual)
  self.assertIn('not derived from uploaded photographs',visual)

 def test_upload_review_only_and_map_drawing_hooks(self):
  js=(STATIC/'app.js').read_text(encoding='utf-8')
  self.assertIn("$('visual-file').addEventListener('change'",js)
  self.assertIn("$('visual-source').value='upload'",js)
  self.assertIn("drawMap(state.arena,'visual-map')",js)
  self.assertIn("review_only:source==='upload'",js)

if __name__=='__main__':unittest.main()
