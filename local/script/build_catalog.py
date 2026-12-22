#!/usr/bin/env python3
"""Build the machine-readable score catalog from pages.json.

Output: docs/wiki/data/catalog.json
Each item carries: id, zh_name, en_name, composer, opus, abc_url, musicxml_url,
original_url, license, format, plus source / pn_prefix / raw_url / page_id.
"""
import json
import os
import re
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SITE_BASE = "https://baojie.github.io/violin/"
RAW_BASE = "https://raw.githubusercontent.com/baojie/violin/master/docs/wiki/"


def original_url(source: str):
    if not source:
        return None
    m = re.search(r"https?://[^\s;)]+", source)
    if m:
        return m.group(0).rstrip(".,;")
    m = re.search(r"Mutopia\s*#(\d+)", source)
    if m:
        return f"https://www.mutopiaproject.org/cgibin/piece-info.cgi?id={m.group(1)}"
    m = re.search(r"IMSLP\s*#(\d+)", source)
    if m:
        return f"https://imslp.org/wiki/Special:ImagefromIndex/{m.group(1)}"
    if "O'Neill's Music of Ireland" in source:
        return "https://imslp.org/wiki/O%27Neill%27s_Music_of_Ireland"
    if "Ryan's Mammoth Collection" in source:
        return "https://imslp.org/wiki/Ryan%27s_Mammoth_Collection_of_Irish_Music"
    # Fallback: a search link for the edition named in source.
    q = source.split(";")[0].strip()[:80]
    return "https://imslp.org/wiki/Special:Search?" + urllib.parse.urlencode({"search": q})


def main():
    pages = json.load(open(os.path.join(ROOT, "docs/wiki/pages.json")))["pages"]
    items = []
    for slug, v in pages.items():
        if v.get("type") != "chapter":
            continue
        abc_rel = v["abc"]
        wid = v["work_id"]
        items.append({
            "id": wid,
            "zh_name": v["label"],
            "en_name": v.get("en_name", ""),
            "composer": v.get("composer", ""),
            "opus": v.get("opus", "") or "",
            "abc_url": SITE_BASE + abc_rel,
            "abc_relative_url": abc_rel,
            "musicxml_url": None,
            "raw_url": RAW_BASE + abc_rel,
            "original_url": original_url(v.get("source", "")) or (
                "https://imslp.org/wiki/Special:Search?" + urllib.parse.urlencode({"search": v.get("en_name") or v["label"]})
            ),
            "license": v.get("license", ""),
            "format": v.get("format", "ABC"),
            "source": v.get("source", ""),
            "key": v.get("key", ""),
            "meter": v.get("meter", ""),
            "pn_prefix": v.get("pn_prefix", ""),
            "page_id": slug,
        })
    # Mutopia LilyPond sources (machine-readable, PD / CC-BY / CC-BY-SA).
    mpath = os.path.join(ROOT, "data/mutopia-index.json")
    if os.path.exists(mpath):
        for m in json.load(open(mpath)):
            local = m.get("local_file") or ""
            items.append({
                "id": f"mutopia-{m['id']}",
                "zh_name": "",
                "en_name": m.get("title", ""),
                "composer": m.get("composer", ""),
                "composer_born": m.get("born", ""),
                "composer_died": m.get("died", ""),
                "opus": m.get("opus", "") or "",
                "abc_url": None,
                "abc_relative_url": None,
                "musicxml_url": None,
                "lilypond_url": m.get("lilypond_url"),
                "lilypond_local_url": SITE_BASE + local if local else None,
                "local_path": local or None,
                "midi_url": m.get("midi_url"),
                "raw_url": RAW_BASE + local if local else None,
                "original_url": m.get("original_url"),
                "license": m.get("license", ""),
                "format": "LilyPond",
                "source": f"Mutopia #{m['id']} — {m.get('source', '')}".strip(" —"),
                "source_type": "mutopia",
                "pn_prefix": "",
                "page_id": None,
            })
    items.sort(key=lambda x: (x.get("pn_prefix") or "9", x["id"]))
    catalog = {
        "schema_version": 1,
        "generated_at": "2026-12-22",
        "wiki": "小提琴谱库",
        "site_base": SITE_BASE,
        "catalog_url": SITE_BASE + "data/catalog.json",
        "count": len(items),
        "fields": {
            "id": "ASCII slug; matches ABC filename stem",
            "zh_name": "中文名",
            "en_name": "英文名",
            "composer": "作曲家",
            "opus": "作品号（可空）",
            "abc_url": "站点 ABC URL",
            "abc_relative_url": "相对站点根的 ABC 路径",
            "musicxml_url": "MusicXML/MXL URL（当前条目暂无，为 null）",
            "raw_url": "GitHub raw ABC URL",
            "original_url": "原版/来源链接（IMSLP/Mutopia 等）",
            "license": "许可证（含公有领域/CC 说明）",
            "format": "谱面格式（ABC / LilyPond）",
            "lilypond_url": "Mutopia 原 LilyPond 网址（LilyPond 条目）",
            "lilypond_local_url": "本站镜像的 LilyPond 源文件网址",
            "midi_url": "Mutopia MIDI 网址",
            "pn_prefix": "章节 PN 前缀 VVV-NNN",
            "page_id": "wiki 页面 slug",
        },
        "items": items,
    }
    out = os.path.join(ROOT, "docs/wiki/data/catalog.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(catalog, f, ensure_ascii=False, indent=2)
    print(f"wrote {len(items)} items -> {out}")


if __name__ == "__main__":
    main()
