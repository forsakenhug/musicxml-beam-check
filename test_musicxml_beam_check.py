import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

CLI = Path(__file__).with_name("musicxml_beam_check.py")
PAIRING = ("begin", "end", "begin", "end")
PRIMARY = ("begin", "continue", "continue", "end")

def score(secondary=PAIRING, *, steps="CDEF", ns=""):
    notes = []
    for i, step in enumerate(steps):
        marks = f'<beam number="1">{PRIMARY[i]}</beam>'
        if secondary is not None:
            marks += f'<beam number="2">{secondary[i]}</beam>'
        notes.append(f'<note><pitch><step>{step}</step><octave>4</octave></pitch>'
                     f'<duration>1</duration><type>16th</type>{marks}</note>')
    return (f'<score-partwise {ns} version="4.0"><part-list><score-part id="P1">'
            '<part-name>Piano</part-name></score-part></part-list><part id="P1">'
            '<measure number="1"><attributes><divisions>4</divisions><time><beats>1</beats>'
            '<beat-type>4</beat-type></time></attributes>' + "".join(notes) +
            '</measure></part></score-partwise>')

class BeamTests(unittest.TestCase):
    def run_cli(self, before, after):
        with TemporaryDirectory() as parent:
            src, dst = (Path(parent) / name for name in ("before.xml", "after.xml"))
            src.write_text(before, encoding="utf-8")
            dst.write_text(after, encoding="utf-8")
            run = subprocess.run([sys.executable, str(CLI), str(src), str(dst)],
                                 capture_output=True, text=True, check=False)
            self.assertEqual(src.read_text(encoding="utf-8"), before)
            self.assertEqual(dst.read_text(encoding="utf-8"), after)
        return run

    def test_primary_stays_but_secondary_pairs_disappear(self):
        run = self.run_cli(score(), score(None))
        self.assertEqual(run.returncode, 1)
        self.assertEqual(json.loads(run.stdout), [
            dict(part=1, measure=1, note=i, level=2, before=mark, after=None)
            for i, mark in enumerate(PAIRING, 1)])

    def test_forward_hook_cannot_be_swapped_with_backward_hook(self):
        run = self.run_cli(score(("forward hook",) + PAIRING[1:]),
                           score(("backward hook",) + PAIRING[1:]))
        self.assertEqual(json.loads(run.stdout), [
            dict(part=1, measure=1, note=1, level=2, before="forward hook", after="backward hook")])

    def test_tertiary_hook_added(self):
        run = self.run_cli(score(), score().replace("</note>", '<beam number="3">forward hook</beam></note>', 1))
        self.assertEqual(json.loads(run.stdout)[0]["level"], 3)

    def test_unchanged_with_namespace_and_doctype(self):
        dst = '<!DOCTYPE score-partwise SYSTEM "partwise.dtd">' + score(ns='xmlns="urn:score"')
        run = self.run_cli(score(), dst)
        self.assertEqual((run.returncode, json.loads(run.stdout)), (0, []))

    def test_moved_pitch_prevents_blind_alignment(self):
        run = self.run_cli(score(), score(steps="DCEF"))
        self.assertEqual(run.returncode, 2)
        self.assertIn("note identity differs", run.stderr)

    def test_edited_note_count_is_not_reported_as_beam_loss(self):
        run = self.run_cli(score(), score(steps="CDE"))
        self.assertEqual(run.returncode, 2)
        self.assertIn("note counts differ", run.stderr)

    def test_bad_annotation_is_an_input_error(self):
        run = self.run_cli(score(), score().replace('number="2"', 'number="1"'))
        self.assertEqual(run.returncode, 2)
        self.assertIn("repeated beam", run.stderr)

if __name__ == "__main__":
    unittest.main()
