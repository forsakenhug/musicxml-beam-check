# MusicXML Beam Check

Compare beam levels before and after importing and exporting a score. Secondary and tertiary beams and hooks can disappear even when the rhythm and primary beam stay unchanged.

```sh
python musicxml_beam_check.py before.musicxml after.musicxml
python -m unittest -v
```

Input: two uncompressed UTF-8 partwise MusicXML files, up to 16 MiB each. Use exports with the same part, measure and note order. The checker reports each change with one-based part, measure and note positions, beam level, and the old and new values. A null means the mark was absent.

Exit codes: 0 unchanged; 1 changed; 2 unreadable, malformed, or not alignable. Only explicitly written beam marks are compared; this is not general MusicXML validation, visual comparison, or support for scores rearranged across voices. It does not rewrite either file. Python 3, no dependencies.
