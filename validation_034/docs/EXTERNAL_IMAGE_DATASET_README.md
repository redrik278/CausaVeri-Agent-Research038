# Optional independent external image dataset

Create folder `G:\CausaVeri-Agent\validation_034\external_heldout` containing only images you have rights/permission to use and a UTF-8 CSV manifest:

```csv
image,front_type,source_id,split
scene01.png,door,independent_camera_session_01,heldout
scene02.png,wall,independent_camera_session_02,heldout
```

Use genuinely independent cameras/renderers or target applications; do not label images taken from the same MiniGrid renderer as external. `front_type` supports: `door`, `ball`, `key`, `wall`, `empty`, `lava`, `goal`, `box`, `other`. Do not include faces, private data or sensitive real-world scenes. Keep label methodology, annotator agreement, capture provenance and license in your own records. Merely putting `source_id` in a CSV is not independently audited provenance.

Without this dataset the scientific flag is `NOT_EVALUATED`, not a failure of installer and not evidence of generalization.
