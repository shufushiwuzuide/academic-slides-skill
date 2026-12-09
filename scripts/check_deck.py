#!/usr/bin/env python3
"""Validate a deck model (source-bound-academic-presentation/1.0) before build.

Checks structure, evidence presence, verbatim-number conventions, and that the
speaker notes do not repeat the slide title/claim/bullets. Exit 0 = model passes;
non-zero = at least one error. The JSON report lists errors and warnings.
"""
import argparse
import json
import re
import sys

SCHEMA = "source-bound-academic-presentation/1.0"
NUMBER_RE = re.compile(r"[0-9][0-9,]*(\.[0-9]+)?([eE][+-]?[0-9]+)?")


def has_number(s):
    return bool(NUMBER_RE.search(s or ""))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("model")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    with open(args.model, "r", encoding="utf-8-sig") as f:
        m = json.load(f)

    errors, warnings = [], []
    if m.get("schema") != SCHEMA:
        errors.append("schema must be %s, got %s" % (SCHEMA, m.get("schema")))
    if not m.get("title"):
        errors.append("missing deck title")
    slides = m.get("slides")
    if not isinstance(slides, list) or not slides:
        errors.append("slides must be a non-empty list")

    for s in slides or []:
        sid = s.get("id", "?")
        if not s.get("id"):
            errors.append("slide missing id")
        if not s.get("role"):
            errors.append("%s: missing role" % sid)
        if not s.get("title"):
            errors.append("%s: missing title" % sid)
        if not s.get("claim"):
            errors.append("%s: missing claim" % sid)

        # evidence for the primary claim
        ce = s.get("claim_evidence")
        if not (isinstance(ce, dict) and ce.get("quote") and ce.get("locator") and ce.get("source")):
            errors.append("%s: claim_evidence missing quote/locator/source" % sid)

        # supporting claims
        for c in s.get("claims") or []:
            eid = c.get("eid", "?")
            if not c.get("text") and not c.get("display"):
                errors.append("%s/%s: supporting claim has no text/display" % (sid, eid))
            if c.get("kind") == "quantitative":
                if not c.get("display"):
                    errors.append("%s/%s: quantitative claim missing verbatim display" % (sid, eid))
                if c.get("display") and not has_number(c["display"]):
                    errors.append("%s/%s: quantitative display has no number" % (sid, eid))
            ev = c.get("evidence")
            if not (isinstance(ev, dict) and ev.get("quote") and ev.get("locator") and ev.get("source")):
                errors.append("%s/%s: supporting claim missing evidence" % (sid, eid))

        # table rows need verbatim cells + evidence
        tbl = s.get("table")
        if tbl:
            if not tbl.get("columns"):
                errors.append("%s: table missing columns" % sid)
            for r in tbl.get("rows") or []:
                if not r.get("cells"):
                    errors.append("%s: table row missing cells" % sid)
                if not r.get("evidence"):
                    errors.append("%s: table row missing evidence" % sid)

        # asset references must resolve
        assets = {a.get("id") for a in s.get("assets") or [] if a.get("id")}
        for ref in s.get("asset_refs") or []:
            if ref not in assets:
                errors.append("%s: dangling asset_ref %s" % (sid, ref))

        # notes must not repeat title/claim/bullets verbatim
        notes = s.get("notes") or {}
        note_text = " ".join(str(notes.get(k) or "") for k in ("transition", "emphasis", "backup", "limits"))
        for label, field in (("title", s.get("title")), ("claim", s.get("claim"))):
            if field and field.strip() and field.strip() in note_text:
                errors.append("%s: notes repeat %s verbatim" % (sid, label))
        for c in s.get("claims") or []:
            t = c.get("text") or ""
            if t.strip() and t.strip() in note_text:
                errors.append("%s: notes repeat a supporting claim verbatim" % sid)
        if not note_text.strip():
            warnings.append("%s: notes empty" % sid)

    report = {"status": "pass" if not errors else "fail",
              "errors": errors, "warnings": warnings,
              "n_slides": len(slides or [])}
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(json.dumps({"status": report["status"], "n_errors": len(errors),
                      "n_warnings": len(warnings), "out": args.out}, ensure_ascii=False))
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
