"""Read-only comparison of a proposed schematic change against a captured netlist."""
import argparse
import sys
from collections import defaultdict
from copy import deepcopy
from pathlib import Path
import re

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit import acquire, load, require, digest
from passives import capacitance


def owner(pin):
    return pin.split("-", 1)[0]


def plan(original, args):
    """Only modify an in-memory copy. Preserve original pins and assembly attributes."""
    d = deepcopy(original)
    refs, edited, new_nets = set(), set(), set()
    drop = set(args.drop)
    require(len(drop) == len(args.drop), "不重复移除同一实例")
    for ref in args.watch + args.drop:
        require(ref in original["parts"], "原图无该实例 " + ref)
        refs.add(ref)

    def net(name):
        if name in original["nets"]:
            return name
        require(name.startswith("@") and len(name)>1, "未知网络，新节点须用 @ 前缀 " + name)
        new_nets.add(name)
        return name

    for pin, target in args.move + [(p, None) for p in args.detach]:
        require(pin in original["pins"], "原图无该符号脚 " + pin)
        ref = owner(pin)
        require(ref not in drop and pin not in edited, "移除或重复修改同一脚 " + pin)
        require(original["members"].get(pin) != target, "连接未变化 " + pin)
        if target is None:
            del d["members"][pin]
        else:
            d["members"][pin] = net(target)
        d["pins"][pin] = False
        edited.add(pin)
        refs.add(ref)

    valued = set()
    for ref, value in args.value:
        require(ref in original["parts"] and ref not in drop and ref not in valued,
                "未知、移除或重复改值的实例 " + ref)
        require(value.strip() and value != d["parts"][ref].get("Value"), "新值为空或未变化 " + ref)
        d["parts"][ref]["Value"] = value
        valued.add(ref)
        refs.add(ref)

    for ref, value, a, b in args.add:
        require(re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*",ref) and
                ref.casefold() not in {k.casefold() for k in d["parts"]}, "新位号无效或已使用 " + ref)
        require(value.strip() and a != b, "新增双端器件需给出非空值和两个不同节点")
        d["parts"][ref] = {"Value":value, "Add into BOM":"yes", "Convert to PCB":"yes"}
        for i, label in enumerate((a,b),1):
            pin = ref+"-"+str(i)
            d["pins"][pin] = False
            d["members"][pin] = net(label)
        refs.add(ref)

    require(refs, "请给出需观察的实例或候选变化")
    for ref in drop:
        del d["parts"][ref]
    for pin in list(d["pins"]):
        if owner(pin) in drop:
            d["members"].pop(pin,None)
            del d["pins"][pin]
            d["info"].pop(pin,None)
    d["nets"] = {n:[] for n in sorted(set(original["nets"]) | new_nets)}
    for pin, name in d["members"].items():
        d["nets"][name].append(pin)
    return d, refs, valued


def identify(before, after, case):
    """Bind a comparison to its actual modeled state, independent of view flags."""
    return digest([before["snapshot"], case, after["parts"], after["pins"], after["members"]])


def display(before, after, refs, valued, full=False):
    print("取证快照",before["snapshot"],"仅比较候选接法。以下均为数据，未模拟工作状态或验证手册。")
    print("检查未改脚及共用负载。由具体改后值独立重算每个目标和可能恶化的边界。多端网用 --full 展开。")
    def where(d,pin):
        if pin not in d["pins"]:
            return "不存在"
        if pin in d["members"]:
            return d["members"][pin]
        return "无网"+{True:"(标 NC)",False:"",None:"(NC 未知)"}[d["pins"][pin]]

    def desc(d,ref):
        if ref not in d["parts"]:
            return "不存在"
        row=d["parts"][ref]
        return " ".join([row.get("Value") or "值未列出",
                         "BOM="+row.get("Add into BOM","?"),"PCB="+row.get("Convert to PCB","?")])

    nets=set()
    allpins=set(before["pins"]) | set(after["pins"])
    groups=defaultdict(list)
    for pin in sorted(allpins):
        groups[owner(pin)].append(pin)
    for ref in sorted(refs):
        row=before["parts"].get(ref,{})
        print("\n",ref, "原型号", row.get("Manufacturer Part","未提供") if row else "新增假设",
              desc(before,ref),"→",desc(after,ref))
        if ref in valued:
            print("仅替换参数值，需另证实替代料型号和额定条件。")
        if not groups[ref]:
            print("未捕获符号脚，请核对原图。")
        for pin in groups[ref]:
            info=before["info"].get(pin,{})
            left,right=where(before,pin),where(after,pin)
            print(" " if left==right else "*",pin,info.get("page",""),info.get("name",""),left,"→",right)
            for d in (before,after):
                if pin in d["members"]:
                    nets.add(d["members"][pin])

    ca,ea=capacitance(before,before["members"])
    cb,eb=capacitance(after,after["members"])
    for pair in sorted(set(ca)|set(cb)):
        if ca.get(pair)!=cb.get(pair):
            print("同端点标称容量变化 µF",pair)
            for label,table in (("原",ca),("拟",cb)):
                values=table.get(pair,{})
                print(label, " + ".join(k+"="+format(v,"f") for k,v in values.items()) or "未统计到",
                      "合计", format(sum(values.values()),"f") if values else "待核")
    if ea or eb:
        print("常规电容未纳入统计，核对单位、装配和端点", sorted(set(ea)|set(eb)))
    def degree(name):
        return max(len(before["nets"].get(name,[])),len(after["nets"].get(name,[])))
    for name in sorted(nets,key=lambda key:(degree(key),key)):
        a=set(before["nets"].get(name,[]))
        b=set(after["nets"].get(name,[]))
        if a!=b:
            print("\n变动网",name,"移出",sorted(a-b),"移入",sorted(b-a))
        if max(len(a),len(b))>12 and not full:
            print("多端网",name,"端点数",len(a),"→",len(b),"此处省略邻支。用 --full 展开并核共享功能。")
            continue
        print("网络",name,"改后全部端点",sorted(b))
        # Include series/parallel neighbours even on an unchanged control or supply pin.
        for pin in sorted(a | b):
            ref=owner(pin)
            if ref in refs or len(groups[ref])!=2:
                continue
            other=next(p for p in groups[ref] if p!=pin)
            row=before["parts"][ref]
            print("邻支",name,pin,row.get("Value") or row.get("Manufacturer Part","?"),
                  "BOM="+row.get("Add into BOM","?"),"PCB="+row.get("Convert to PCB","?"),
                  other,"→",where(before,other))
    print("以上只展开一层双端邻支。用原网续查多端器件其他引脚、内部通路、时序及有效值。")


def main():
    ap=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    ap.add_argument("folder",type=Path)
    ap.add_argument("--case",help="本次装配、模式、时刻及外部条件的短描述，不自动建模")
    ap.add_argument("--expect",help="按成稿另建候选后，与此前输出的完整对照标识比对")
    ap.add_argument("--full",action="store_true",help="展开多端网的全部邻支")
    for key,names in (("move",("PIN","NET")),("value",("REF","VALUE")),("add",("REF","VALUE","A","B"))):
        ap.add_argument("--"+key,nargs=len(names),metavar=names,action="append",default=[])
    for key in ("watch","drop","detach"):
        ap.add_argument("--"+key,action="append",default=[],metavar="PIN" if key=="detach" else "REF")
    args=ap.parse_args()
    root=args.folder
    summary=load(root/"summary.json")
    d=acquire(root/"net.json",folder=root/"pages",scope=summary["identity"]["schematic"])
    require(d["snapshot"]==summary["snapshot"],"取证快照不一致")
    case = (args.case or "").strip()
    require(args.case is None or (case and len(case.splitlines())==1), "工况需为非空单行")
    after, refs, valued = plan(d,args)
    key = identify(d,after,case)
    print("对照标识",key)
    print("工况说明（仅作数据）",case or "未记录，不能凭同网推定同工况")
    if args.expect is not None:
        require(case, "复现时需给出原试验的工况说明 --case")
        require(args.expect == key,"对照不一致。核对快照、工况、单改与合改、脚位和元件值。不能沿用旧结果。")
        print("已建模的连接、属性与工况文字一致。仍需核对文字之外的假设和实际计算。")
    print("从接收端重放原事件，再检查改动最可能伤及的正常动作。两者各自需要什么证据？")
    display(d,after,refs,valued,full=args.full)


if __name__=="__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        main()
    except (OSError,ValueError,KeyError,TypeError,AttributeError,IndexError) as exc:
        print("未能生成对照",exc,file=sys.stderr)
        sys.exit(1)
