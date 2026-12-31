"""Concise schematic views. No inference of pin functions or conduction."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import audit
from passives import cap_text


def show(d, mode, keys):
    parts, nets, members, info = (d[k] for k in ("parts","nets","members","info"))
    pins = d["pins"]
    # 2026-12-31: expose unresolved instances even when no endpoint exists.
    empty = d["identity"].get("empty_pin_instances", {})
    for ref, row in sorted(empty.items()):
        print("空脚表待复核", ref, row["uuid"], row["instance"])
    grouped = defaultdict(list)
    for pin in pins:
        grouped[pin.split("-",1)[0]].append(pin)

    def attr(r):
        a = parts[r]
        vals = list(dict.fromkeys(a[k] for k in ("Manufacturer","Manufacturer Part","PARTTYPE",
                             "Supplier Part","Value","Name","FOOTPRINT") if a.get(k)))
        return " / ".join(vals)+" | BOM="+a.get("Add into BOM","?")+" PCB="+a.get("Convert to PCB","?")

    def connection(pin):
        if pin in members:
            net=members[pin]
            return net+" ["+str(len(nets[net]))+"]"
        return {True:"无网，标 NC",False:"无网，未标 NC",None:"无网，NC 未知"}[pins[pin]]

    def desc(p):
        s=info[p]
        return str(s["page"])+" | "+p+" ("+str(s["name"] or "?")+")"

    if mode=="links":
        # Show shared dependencies without inferring direction or crossing components.
        targets = set(keys)
        for ref in sorted(targets):
            audit.require(ref in parts,"未知位号 "+ref)
        print("指定实例的全部相连网" if targets else "跨页或至少三个实例共用的网。局部两端路径另查 part / pin。")
        print("每个功能沿接收端找一次真实使用事件。若各脚接对，哪项共享条件仍可能使它失败？")
        shown = 0
        for net, ends in sorted(nets.items()):
            refs = {p.split("-",1)[0] for p in ends}
            pages = defaultdict(list)
            for pin in sorted(ends):
                pages[info[pin]["uuid"]].append(pin)
            if targets:
                if not targets.intersection(refs):
                    continue
            elif len(pages)<2 and len(refs)<3:
                continue
            print(net, "端点数",len(ends))
            for uid, group in sorted(pages.items()):
                print(" ", d["identity"]["pages"][uid], uid, " ".join(group))
            shown += 1
        print("共", shown, "网。含选装。只表示同网，不推定同时作用、驱动或实装。无网脚另查 loose。")
        return
    if mode in ("inventory","loose","caps"):
        audit.require(not keys,"本视图不接受额外参数")
    else:
        audit.require(keys,"需要查询的对象")
    if mode=="inventory":
        for uid,name in d["identity"]["pages"].items():
            present = {p.split("-",1)[0] for p,s in info.items() if s["uuid"]==uid}
            refs=sorted(present | {r for r,row in empty.items() if row["uuid"]==uid})
            print("\n",name,uid,"实例位号数",len(refs))
            for r in refs:
                print(r, attr(r))
    elif mode=="source":
        print("以下为工程原始属性。先核对实物身份，按 C 号取 LCSC 对应 PDF，再查本厂原件、修订与例外。")
        print("把当前动作转成接收端所需的量。既查器件特性，也查实际用途下系统要满足的应用条件。记录适用原页到 docs/SOURCES.md。")
        for r in dict.fromkeys(keys):
            audit.require(r in parts,"未知位号 "+r)
            row=parts[r]
            code=(row.get("Supplier Part") or "").strip()
            match=re.fullmatch(r"C[0-9]+",code,re.I)
            record={k:row.get(k) for k in ("Manufacturer","Manufacturer Part","PARTTYPE",
                    "FOOTPRINT","Supplier","Supplier Part","Add into BOM","Convert to PCB")}
            record["ref"]=r
            record["lookup"]=code.upper() if match else "未识别 C 号，核对库属性、BOM 和厂商完整订货号"
            print(json.dumps(record,ensure_ascii=False))
    elif mode=="part":
        for r in keys:
            audit.require(r in parts,"未知位号 "+r)
            print(r,attr(r))
            for p in grouped[r]:
                print(desc(p),connection(p))
    elif mode in ("net","pin"):
        for key in keys:
            if mode=="pin":
                audit.require(key in pins,"未知脚 "+key)
                if key not in members:
                    print(desc(key), connection(key))
                    continue
                net=members[key]
            else:
                net=key
            audit.require(net in nets, "未知网络 "+net)
            print("\n",net,"完整成员数",len(nets[net]))
            for p in nets[net]:
                r=p.split("-",1)[0]
                print(desc(p),attr(r))
                if len(grouped[r])==2:
                    q=next(i for i in grouped[r] if i!=p)
                    print("  另一端",desc(q),connection(q))
    elif mode=="loose":
        for p,v in pins.items():
            if p not in members or len(nets[members[p]])==1 or v is None:
                print(desc(p),connection(p),"NC 标志",v)
        for n in d["counts"]["empty"]:
            print("无成员网络",n)
    else:
        print("仅按常规电容位号、可解析单位、双脚、入 BOM 且转 PCB 汇总标称值。")
        for row in cap_text(d):
            print(row)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("folder",type=Path)
    ap.add_argument("mode",choices=["inventory","links","source","part","pin","net","loose","caps"])
    ap.add_argument("keys",nargs="*")
    ap.add_argument("--scope")
    args=ap.parse_args()
    root=args.folder
    session=root/"session.json"
    scope=args.scope or (audit.load(session)["scope"] if session.exists() else None)
    d=audit.acquire(root/"net.json",folder=root/"pages",scope=scope)
    summary=root/"summary.json"
    if summary.exists():
        audit.require(audit.load(summary)["snapshot"]==d["snapshot"],"快照与当前证据不一致")
    print("快照",d["snapshot"],"符号记录，需另核实实物与手册")
    if args.mode=="source" and not (root.resolve().parent/"notes"/"functional-notes.md").is_file():
        print("尚未见功能笔记。先明确要保证的负载动作与最关键工况，带着该问题取证。")
    show(d,args.mode,args.keys)


if __name__=="__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError, AttributeError, IndexError) as exc:
        print("查询未完成",exc,file=sys.stderr)
        sys.exit(1)
