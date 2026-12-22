#!/usr/bin/env python3
"""Convert Mutopia LilyPond sources to MusicXML (.mxl) via LilyPond MIDI + music21.

Outputs docs/wiki/data/musicxml/mutopia-<id>.mxl and updates data/mutopia-index.json
with musicxml_local, musicxml_part, musicxml_source_midis, conversion_status.
Requires: LILYPOND_DIR env with bin/lilypond, bin/convert-ly; python with music21.
"""
import copy
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRATCH = os.path.join(ROOT, "local/tmp/conv2")
LILY = os.environ.get("LILYPOND_DIR", os.path.join(ROOT, "local/tmp/lily/lilypond-2.24.4"))
LILYBIN = os.path.join(LILY, "bin", "lilypond")
CONVERTLY = os.path.join(LILY, "bin", "convert-ly")
OUT = os.path.join(ROOT, "docs/wiki/data/musicxml")

from music21 import converter, stream, metadata  # noqa: E402


def main_candidates(src_dir):
    lys = []
    for r, _, fs in os.walk(src_dir):
        for f in fs:
            if f.endswith((".ly", ".ily")):
                p = os.path.join(r, f)
                try:
                    txt = open(p, encoding="utf-8", errors="ignore").read()
                except OSError:
                    continue
                lys.append((p, txt))
    referenced = set()
    for p, txt in lys:
        for inc in re.findall(r'\\include\s+"([^"]+)"', txt):
            referenced.add(os.path.basename(inc))
    cands = []
    for p, txt in lys:
        if not p.endswith(".ly"):
            continue
        b = os.path.basename(p)
        if b in referenced:
            continue
        includes = len(re.findall(r'\\include\s+"', txt))
        score = 5 if "score" in b.lower() else 0
        book = 3 if re.search(r'\\(book|bookpart|score)\b', txt) else 0
        penalty = -8 if any(k in b.lower() for k in ("header", "defs", "layout", "functions", "makefile")) else 0
        # prefer wrappers with includes and score/book; avoid part fragment files
        rank = includes * 2 + score + book + penalty
        if "midi" in b.lower():
            rank += 6
        bl = b.lower()
        if "violin" in bl or "violon" in bl:
            rank += 10
        if any(k in bl for k in ("viola", "cello", "violoncello", "bass")):
            rank -= 6
        if re.match(r"^\d+-", bl) or f.lower() in ("paper.ily", "header.ily"):
            rank -= 8
        cands.append((rank, len(txt), p))
    cands.sort(reverse=True)
    return [p for _, _, p in cands]


def _strip_paper_block(txt):
    i = txt.find("\\paper")
    if i < 0:
        return txt
    j = txt.find("{", i)
    if j < 0:
        return txt
    depth = 0
    k = j
    while k < len(txt):
        if txt[k] == "{":
            depth += 1
        elif txt[k] == "}":
            depth -= 1
            if depth == 0:
                return txt[:i] + txt[k + 1:]
        k += 1
    return txt


def normalize_sources(workdir):
    """Repair old-version constructs that block 2.24 parsing (irrelevant to MIDI)."""
    for r, _, fs in os.walk(workdir):
        for f in fs:
            if not f.endswith((".ly", ".ily")):
                continue
            p = os.path.join(r, f)
            try:
                txt = open(p, encoding="utf-8", errors="ignore").read()
            except OSError:
                continue
            orig = txt
            if "print-page-number-check-first" in txt:
                txt = _strip_paper_block(txt)
            txt = re.sub(r"(?m)^(\s*)\\mark\s*$", r"\1\\mark \\default", txt)
            txt = re.sub(r"\\mark\s+(?=\\undo\b)", "", txt)
            if txt != orig:
                open(p, "w", encoding="utf-8").write(txt)


def prepare(item, workdir):
    src = os.path.join(ROOT, "docs/wiki", item["local_file"])
    os.makedirs(workdir, exist_ok=True)
    if src.endswith(".zip"):
        zipfile.ZipFile(src).extractall(workdir)
    else:
        shutil.copyfile(src, os.path.join(workdir, os.path.basename(src)))
    normalize_sources(workdir)
    # multi-movement editions split as 1-violin.ly .. N-violin.ly: make a wrapper
    numbered = {}
    for r, _, fs in os.walk(workdir):
        for f in fs:
            m = re.match(r"^(\d+)-violin\.ly$", f)
            if m:
                numbered[int(m.group(1))] = os.path.relpath(os.path.join(r, f), os.path.dirname(os.path.join(r, f)))
    if len(numbered) >= 2:
        first = None
        for r, _, fs in os.walk(workdir):
            if any(f in fs for f in ("%d-violin.ly" % min(numbered),)):
                first = r
                break
        if first:
            with open(os.path.join(first, "_all_violin.ly"), "w", encoding="utf-8") as fh:
                for k in sorted(numbered):
                    fh.write('\\include "%d-violin.ly"\n' % k)


def compile_midi(main, workdir, outbase, timeout=180):
    env = dict(os.environ)
    env["PATH"] = os.path.join(LILY, "bin") + ":" + env.get("PATH", "")
    r = subprocess.run([LILYBIN, "-dno-print-pages", "-o", outbase, main],
                       cwd=workdir, env=env, capture_output=True, text=True, timeout=timeout)
    parent = os.path.dirname(outbase)
    mids = sorted(set(glob.glob(outbase + "*.midi")
                      + glob.glob(os.path.join(parent, "*.midi"))
                      + glob.glob(os.path.join(parent, "*.mid"))
                      + glob.glob(workdir + "/**/*.midi", recursive=True)
                      + glob.glob(workdir + "/**/*.mid", recursive=True)))
    return r, mids


def clean_out(outbase):
    parent = os.path.dirname(outbase)
    for f in glob.glob(outbase + "*") + glob.glob(os.path.join(parent, "*.midi")) + glob.glob(os.path.join(parent, "*.mid")):
        try:
            os.remove(f)
        except OSError:
            pass


def midi_order(paths, outbase):
    # base .midi is first score; -1, -2 ... follow; named outputs sort naturally
    def key(p):
        s = os.path.basename(p)[len(os.path.basename(outbase)):]
        if s in ("", ".midi"):
            return (0, ())
        s = s.replace(".midi", "").replace(".mid", "")
        parts = re.split(r"(\d+)", s)
        return (1, tuple((0, int(x)) if x.isdigit() else (1, x) for x in parts if x))
    return sorted(paths, key=key)


def _insts(p):
    return " ".join(str(getattr(i, "instrumentName", "") or "") for i in p.recurse().getElementsByClass("Instrument")).lower()


def _has_violin_name(s):
    s = (s or "").lower()
    for bad in ("violoncello", "violoncelle", "violoncelli", "violonc"):
        s = s.replace(bad, " ")
    return any(k in s for k in ("violin", "violino", "violon", "violine")) or bool(re.search(r"(^|\b)(vl|vi|vln)(\b|[0-9])", s))


def pick_violin(s, title=""):
    parts = list(s.parts)
    if len(parts) == 1:
        p = parts[0]
        nm = (p.partName or "").strip().lower().lstrip(":")
        insts = _insts(p)
        if _has_violin_name(insts) or _has_violin_name(nm):
            return p
        if "piano" not in insts and _has_violin_name((title or "").lower()):
            return p
        return None
    scored = []
    for p in parts:
        nm = (p.partName or "").strip().lower().lstrip(":")
        score = 0
        if "violin" in nm or "violon" in nm or "violino" in nm or "violine" in nm:
            score += 10
        if "solo" in nm:
            score += 20
        if "principal" in nm:
            score += 15
        if re.search(r'violin\s*(i|1)\b|violino\s*(i|1)\b|violon\s*(i|1)\b', nm):
            score += 3
        if "piano" in nm or "basso" in nm or "continuo" in nm or "viola" in nm or "cello" in nm:
            score -= 5
        insts = " ".join(str(getattr(i, "instrumentName", "") or "") for i in p.recurse().getElementsByClass("Instrument")).lower()
        if "violin" in insts or "violino" in insts or "violon" in insts:
            score += 12
        if "piano" in insts and "violin" not in insts:
            score -= 5
        if nm in ("", "\\new:", "one:", "one"):
            score += 10
        if _has_violin_name(insts) or _has_violin_name(nm):
            if score >= 10:
                scored.append((score, p))
    if not scored:
        return None
    scored.sort(key=lambda x: -x[0])
    return scored[0][1]


def clean_part_label(pname, insts, title=""):
    s = (pname or "").strip().lstrip(":").lower()
    if "solo" in s or "solo" in insts:
        return "Solo Violin"
    s_clean = s
    for bad in ("violoncello", "violoncelle", "violoncelli", "violonc"):
        s_clean = s_clean.replace(bad, " ")
    if any(k in s_clean for k in ("violin", "violino", "violon", "violine")) or re.search(r"(^|[^a-z])(vl|vi|vln)([0-9]|[^a-z]|$)", s_clean):
        if re.search(r"(ii|2|two)$", s) and not re.search(r"i[^i]|1", s):
            return "Violin II"
        if re.search(r"(i|1|one)$", s):
            return "Violin I"
        if re.search(r"[av]$", s):
            return "Violin"
        return "Violin"
    return "Violin"


def convert_item(item):
    i = item["id"]
    workdir = os.path.join(SCRATCH, str(i), "src")
    if os.path.exists(workdir):
        shutil.rmtree(workdir)
    prepare(item, workdir)
    cands = main_candidates(workdir)
    if not cands:
        return dict(id=i, status="no_main")
    outbase = os.path.join(SCRATCH, str(i), "out")
    os.makedirs(os.path.dirname(outbase), exist_ok=True)
    clean_out(outbase)
    mids = []
    used = None
    for main in cands[:8]:
        clean_out(outbase)
        try:
            r, mids = compile_midi(main, workdir, outbase)
        except subprocess.TimeoutExpired:
            r, mids = None, []
        if mids:
            used = main
            break
    if not mids:
        # upgrade syntax with convert-ly on all .ly/.ily, retry top candidate
        for p in glob.glob(workdir + "/**/*.ly", recursive=True) + glob.glob(workdir + "/**/*.ily", recursive=True):
            subprocess.run([CONVERTLY, "-e", p], cwd=workdir, capture_output=True, text=True, timeout=60)
        for main in cands[:5]:
            clean_out(outbase)
            try:
                r, mids = compile_midi(main, workdir, outbase)
            except subprocess.TimeoutExpired:
                mids = []
            if mids:
                used = main
                break
    if not mids:
        return dict(id=i, status="compile_failed")
    mids = midi_order(mids, outbase)
    # parse and pick violin parts
    sc = stream.Score()
    part_out = stream.Part(id="P1")
    part_out.partName = None
    part_names = []
    n_meas = 0
    for mf in mids:
        try:
            s = converter.parse(mf)
        except Exception as e:
            continue
        p = pick_violin(s, item.get("title", ""))
        if p is None:
            continue
        pname = (p.partName or "").strip().lstrip(":")
        label = clean_part_label(pname, _insts(p), item.get("title", ""))
        part_names.append(label)
        if part_out.partName is None:
            part_out.partName = label
        p.quantize([4, 8, 16, 3], inPlace=True)
        p.makeMeasures(inPlace=True)
        for m in list(p.getElementsByClass("Measure")):
            n_meas += 1
            mm = copy.deepcopy(m)
            mm.number = n_meas
            part_out.append(mm)
    if n_meas == 0 or len(list(part_out.recurse().notes)) == 0:
        return dict(id=i, status="no_violin_part", mids=len(mids))
    sc.metadata = metadata.Metadata()
    sc.metadata.title = item.get("title", "")
    sc.metadata.composer = item.get("composer", "")
    sc.insert(0, part_out)
    os.makedirs(OUT, exist_ok=True)
    rel = f"data/musicxml/mutopia-{i}.mxl"
    dest = os.path.join(ROOT, "docs/wiki", rel)
    try:
        sc.write("mxl", fp=dest)
        # validate
        chk = converter.parse(dest)
        n2 = len(list(chk.recurse().notes))
    except Exception as e:
        if os.path.exists(dest):
            os.remove(dest)
        return dict(id=i, status="write_failed", error=str(e)[:200])
    return dict(id=i, status="ok", musicxml_local=rel, part=", ".join(sorted(set(part_names))),
                measures=n_meas, notes=n2, movements=len(part_names),
                main=os.path.relpath(used, workdir), mids=len(mids))


def main():
    import multiprocessing as mp
    items = json.load(open(os.path.join(ROOT, "data/mutopia-index.json")))
    only = set(sys.argv[1:]) if len(sys.argv) > 1 else None
    todo = [x for x in items if not only or str(x["id"]) in only]
    with mp.Pool(6) as pool:
        results = pool.map(convert_item, todo)
    by_id = {str(x["id"]): x for x in results}
    changed = 0
    for x in items:
        r = by_id.get(str(x["id"]))
        if not r:
            continue
        if r["status"] == "ok":
            x["musicxml_local"] = r["musicxml_local"]
            x["musicxml_part"] = r["part"]
            x["musicxml_measures"] = r["measures"]
            x["musicxml_movements"] = r["movements"]
            x["conversion_status"] = "ok"
            changed += 1
        else:
            x["conversion_status"] = r["status"]
            x["conversion_detail"] = r.get("error") or r.get("mids", "")
            old = x.get("musicxml_local")
            if old and x.get("conversion_status") != "ok":
                try:
                    os.remove(os.path.join(ROOT, "docs/wiki", old))
                except OSError:
                    pass
            for k in ("musicxml_local", "musicxml_part", "musicxml_measures", "musicxml_movements"):
                x.pop(k, None)
    json.dump(items, open(os.path.join(ROOT, "data/mutopia-index.json"), "w"), ensure_ascii=False, indent=2)
    from collections import Counter
    print(Counter(r["status"] for r in results))
    for r in results:
        if r["status"] != "ok":
            print("FAIL", r)


if __name__ == "__main__":
    main()
