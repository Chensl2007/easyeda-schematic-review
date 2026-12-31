"""Track agent-raised questions and check explicit as-drawn facts in the report."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit

EVENT = re.compile(r"^\s*(?:[-*]\s+)?(待查|重算|已核|缺口)\s*[｜|](.*)$")
OPEN = {"待查", "重算"}


def questions(lines):
    """Keep the original question alongside the latest disposition, even after a gap."""
    history, latest, errors = [], {}, []
    for n, line in enumerate(lines, 1):
        m = EVENT.match(line)
        if not m:
            continue
        kind, rest = m.groups()
        cols = re.split("[｜|]", rest, maxsplit=1)
        if len(cols) != 2 or not all(x.strip() for x in cols):
            errors.append("笔记行 %d 需写 状态｜短名｜内容" % n)
            continue
        key, text = (x.strip() for x in cols)
        if kind == "待查":
            if key in latest:
                errors.append("笔记行 %d 问题短名重复 %s，原问题变化用重算" % (n, key))
                continue
        elif key not in latest:
            errors.append("笔记行 %d 找不到原问题 %s" % (n, key))
            continue
        history.append([kind, key, text])
        latest[key] = dict(line=n, kind=kind, text=text,
                           question=latest[key]["question"] if key in latest else text)
    return history, latest, errors


def mapping(report, data):
    """Compare the actual words of each marked span. No inference across a part."""
    count, errors, results = 0, [], []
    for n, line in enumerate(report.splitlines(), 1):
        for m in re.finditer("实接\\s*\x60", line):
            end = line.find("\x60", m.end())
            if end < 0:
                errors.append("报告行 %d 实接标记未结束" % n)
                continue
            for pair in re.split("[,，]", line[m.end():end]):
                pair = pair.strip()
                terms = [x.strip() for x in pair.split("=")]
                prefix = "报告行 %d %s" % (n, pair)
                if len(terms) != 2 or not all(terms):
                    errors.append(prefix + " 需要两个明确端点")
                    continue
                count += 1
                actual, seen, ok = [], set(), True
                for term in terms:
                    pin, sep, label = term.partition(":")
                    if pin not in data["pins"] or pin in seen:
                        actual.append(term + " 未知或重复端点")
                        ok = False
                        continue
                    seen.add(pin)
                    name = str(data["info"][pin]["name"] or "")
                    net = data["members"].get(pin)
                    actual.append("%s:%s → %s" % (pin, name, net or "无网"))
                    if not net or (sep and (not label or label != name)):
                        ok = False
                if ok:
                    ok = len({data["members"][p] for p in seen}) == 1
                msg = prefix + " 实读 " + " / ".join(actual)
                (results if ok else errors).append(msg)
    return count, errors, results


def local(base, rel):
    p = base / rel
    audit.require(p.resolve() == p and not p.is_symlink(), "路径异常 " + rel)
    return p


def run(base, final):
    folder = local(base, "evidence")
    summary = audit.load(local(folder, "summary.json"))
    snapshot = summary["snapshot"]
    notes = local(base, "notes/functional-notes.md").read_text(encoding="utf-8-sig")
    events, items, errors = questions(notes.splitlines())
    archive = local(base, "notes/questions.jsonl")
    previous = []
    if archive.exists():
        audit.require(archive.is_file() and archive.stat().st_nlink == 1, "笔记存档路径异常")
        for line in archive.read_text(encoding="utf-8").splitlines():
            stamp, event = json.loads(line)
            audit.require(stamp == snapshot, "问题存档与本次快照不同")
            previous.append(event)
    if not events:
        errors.append("未找到问题记录。回到使用动作查漏，不能据空记录报通过。")
    if events[:len(previous)] != previous:
        errors.append("已留存的问题或结果被覆盖。按原顺序恢复，新增证据追加重算。")
        for i, event in enumerate(previous):
            if i >= len(events) or events[i] != event:
                print("原记录", i+1, event)
    if not final and not errors and len(events) > len(previous):
        origin = audit.load(local(base, "origin.json"))
        project = Path(origin["index"]).resolve().parent
        audit.require(base != project and project not in base.parents, "运行目录必须在工程外")
        with archive.open("a", encoding="utf-8") as fp:
            for event in events[len(previous):]:
                fp.write(json.dumps([snapshot, event], ensure_ascii=False) + "\n")
    print("快照", snapshot, "问题数", len(items), "以下均为记录，仍须核对证据与处置。")
    for key, item in items.items():
        kind = item["kind"]
        print(key, item["question"], "→", kind, "行", item["line"],
              item["text"] if kind != "待查" else "")
        if final and kind in OPEN:
            errors.append(key + " 尚待查证或重算")
    if final:
        if not previous or len(events) > len(previous):
            errors.append("未保存全部问题进展。核实原记录并运行 track 后重查。")
        session = local(folder, "session.json")
        scope = audit.load(session)["scope"] if session.exists() else None
        data = audit.acquire(folder/"net.json", folder=folder/"pages", scope=scope)
        audit.require(data["snapshot"] == snapshot, "当前证据与快照不符")
        # 2026-12-31: successful consistency checks cannot clear empty symbols.
        for ref in data["counts"].get("empty_pins_review", []):
            errors.append(ref + " 符号脚表为空，须独立确认是否为无电气脚的器件")
        raw = local(base, "report.md").read_bytes()
        text = raw.decode("utf-8-sig")
        audit.require(text.strip(), "报告为空")
        count, mismatches, results = mapping(text, data)
        errors.extend(mismatches)
        print("报告 SHA256", hashlib.sha256(raw).hexdigest(), "明确同网对数", count)
        if not count:
            errors.append("未覆盖直接连接。检查标记或独立逐项核对，不能宣称工具已验证。")
        for msg in results:
            print("同网", msg)
    for err in errors:
        print("需复查", err)
    print("仅比较原图中明确标记的端点及问题记录。未验证手册、实际工作、未标文字或改后状态。")
    return 2 if errors else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mode", choices=("track", "final"))
    ap.add_argument("run", type=Path)
    args = ap.parse_args()
    try:
        sys.exit(run(args.run.resolve(strict=True), args.mode == "final"))
    except (ValueError, OSError, KeyError, TypeError, AttributeError, IndexError) as exc:
        print("核对未完成", exc, file=sys.stderr)
        sys.exit(1)
