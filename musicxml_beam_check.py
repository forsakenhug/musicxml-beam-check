"""Compare authored beam annotations in paired MusicXML exports."""
import argparse
import json
import sys
import xml.etree.ElementTree as ET

LIMIT = 16 * 1024 * 1024
MARKS = {"begin", "continue", "end", "forward hook", "backward hook"}

def read_score(path):
    with open(path, "rb") as source:
        raw = source.read(LIMIT + 1)
    if len(raw) > LIMIT:
        raise ValueError("XML exceeds 16 MiB")
    xml = raw.decode("utf-8-sig")
    if "<!ENTITY" in xml:
        raise ValueError("XML entity declarations are not supported")
    root = ET.fromstring(xml)
    for item in root.iter():
        item.tag = item.tag.rsplit("}", 1)[-1]
    if root.tag != "score-partwise":
        raise ValueError("expected score-partwise MusicXML")
    result = []
    for part in root.findall("part"):
        measures = []
        for measure in part.findall("measure"):
            notes = []
            for note in measure.findall("note"):
                identity = (note.findtext("voice", "1"), note.findtext("staff", "1"),
                            *(note.find(name) is not None for name in ("chord", "grace", "cue", "rest")),
                            *(note.findtext(name) for name in (
                                "pitch/step", "pitch/alter", "pitch/octave",
                                "unpitched/display-step", "unpitched/display-octave")))
                marks = {}
                for beam in note.findall("beam"):
                    level = int(beam.get("number", "1"))
                    value = (beam.text or "").strip()
                    if level not in range(1, 9) or level in marks or value not in MARKS:
                        raise ValueError("invalid or repeated beam annotation")
                    marks[level] = value
                notes.append((identity, marks))
            measures.append(notes)
        result.append(measures)
    if not any(measures for measures in result):
        raise ValueError("score has no measures")
    return result

def compare(src, dst):
    if len(src) != len(dst):
        raise ValueError("part counts differ; cannot align notes")
    changes = []
    for part, (one, two) in enumerate(zip(src, dst), 1):
        if len(one) != len(two):
            raise ValueError(f"part {part}: measure counts differ")
        for measure, (left, right) in enumerate(zip(one, two), 1):
            if len(left) != len(right):
                raise ValueError(f"part {part}, measure {measure}: note counts differ")
            for note, ((a, old), (b, new)) in enumerate(zip(left, right), 1):
                if a != b:
                    raise ValueError(f"part {part}, measure {measure}, note {note}: note identity differs")
                for level in sorted(old.keys() | new.keys()):
                    if old.get(level) != new.get(level):
                        changes.append(dict(part=part, measure=measure, note=note, level=level,
                                            before=old.get(level), after=new.get(level)))
    return changes

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before")
    parser.add_argument("after")
    args = parser.parse_args()
    try:
        changes = compare(read_score(args.before), read_score(args.after))
    except (OSError, ValueError, ET.ParseError) as exc:
        print(f"Cannot compare: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(changes, indent=2))
    return int(bool(changes))

if __name__ == "__main__":
    raise SystemExit(main())
