"""Group nominal capacitances by unordered pairs of nets. No electrical verdict."""
from decimal import Decimal
import re


def magnitude(value, kind):
    """Return microfarads or ohms. Reject ambiguous suffixes and missing units."""
    if not isinstance(value, str):
        return None
    pattern = (r"([0-9]+(?:\.[0-9]+)?)\s*([pnuµμm]?)F" if kind=="C" else
               r"([0-9]+(?:\.[0-9]+)?)\s*([mkKM]?)(?:Ω|ohm|Ohm|R)")
    match = re.fullmatch(pattern, value.strip())
    if not match:
        return None
    scales = ({"p":-6, "n":-3, "u":0, "µ":0, "μ":0, "m":3, "":6} if kind=="C" else
              {"m":-3,"":0,"k":3,"K":3,"M":6})
    result = Decimal(match[1]).scaleb(scales[match[2]])
    return result if Decimal("1e-12") <= result <= Decimal("1e12") else None


def pair(d, members, name):
    pins = [p for p in (d["pins"] or {}) if p.split("-",1)[0]==name]
    props = d["parts"].get(name, {})
    if (len(pins)!=2 or any(d["pins"][p] is not False or p not in members for p in pins)
        or members[pins[0]]==members[pins[1]] or props.get("Add into BOM")!="yes"
        or props.get("Convert to PCB")!="yes" or d["counts"]["encoding_warning"]):
        return None
    return pins


def capacitance(d, members):
    groups, excluded = {}, []
    for name, props in sorted(d["parts"].items()):
        if not re.fullmatch(r"C[0-9]+[A-Za-z]*", name):
            continue
        pins = pair(d,members,name)
        uf = magnitude(props.get("Value"),"C")
        if not pins or uf is None:
            excluded.append(name)
            continue
        key = tuple(sorted(members[p] for p in pins))
        groups.setdefault(key,{})[name]=uf
    return groups, excluded


def cap_text(d):
    groups, excluded = capacitance(d,d["members"])
    for (a,b), parts in sorted(groups.items()):
        total = format(sum(parts.values()).normalize(),"f")
        names = "、".join("%s %s"%(k,d["parts"][k]["Value"]) for k in parts)
        yield "%s ↔ %s　%s µF　%s"%(a,b,total,names)
    if excluded:
        yield "未计入（BOM 标志、端点或单位需核查）　"+"、".join(excluded)
