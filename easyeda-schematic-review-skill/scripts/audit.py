"""Read-only EasyEDA Protel2 facts and evidence checks. Python 3.8+."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
from datetime import datetime


def require(test, message):
    if not test:
        raise ValueError(message)


def unique(items):
    result = {}
    for key, val in items:
        require(key not in result, "重复键 " + key)
        result[key] = val
    return result


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"), object_pairs_hook=unique)


def parse(raw):
    text = raw.decode("utf-8-sig").replace("\r\r\n", "\n").replace("\r\n", "\n").replace("\r", "\n")
    require("\0" not in text, "疑似 UTF-16，需 UTF-8")
    lines = text.split("\n")
    require(lines[0].strip().upper() == "PROTEL NETLIST 2.0", "需要 Protel2 原文")
    parts, nets, members = {}, {}, {}
    i = 1
    while i < len(lines):
        marker = lines[i].strip()
        i += 1
        if not marker:
            continue
        require(marker in ("[", "("), "非法块起始行 %d" % i)
        stop = "]" if marker == "[" else ")"
        start = i
        while i < len(lines) and lines[i].strip() != stop:
            i += 1
        require(i < len(lines), "块未闭合，起始行 %d" % start)
        block = [line.strip() for line in lines[start:i]]
        i += 1
        if marker == "[":
            if block[-2:] == ["", "*"]:
                block = block[:-2]
            require(len(block) % 2 == 0, "属性错位，起始行 %d" % start)
            props = unique(zip(block[::2], block[1::2]))
            ref = props.get("DESIGNATOR")
            require(ref and not any(c.isspace() for c in ref) and ref not in parts and "-" not in ref, "重复、无效或有歧义的位号 %s" % ref)
            parts[ref] = props
        else:
            block = [line for line in block if line]
            require(block and block[0] not in nets, "空块或重复网络，起始行 %d" % start)
            name = block[0]
            nets[name] = []
            for line in block[1:]:
                pin = line.split()[0]
                require(pin not in members, "重复网络成员 " + pin)
                nets[name].append(pin)
                members[pin] = name
    require(parts, "没有元件块")
    for pin in members:
        ref, _, num = pin.partition("-")
        require(ref in parts and num, "未知位号或缺脚号 " + pin)
    return parts, nets, members



# The CLI returns JSON with a second, often stringified JSON payload.
def unpack(path):
    obj = load(path)
    require(isinstance(obj, dict), "预期对象 " + str(path))
    require(not obj.get("truncated") and not obj.get("error"), "外层返回截断或失败 "+str(path))
    if "ok" in obj:
        require(obj["ok"] is True, "调用失败 " + str(path))
        if "value" in obj:
            obj = obj["value"]
            if isinstance(obj, str):
                obj = json.loads(obj, object_pairs_hook=unique)
    require(isinstance(obj, dict) and not obj.get("err") and not obj.get("error")
            and obj.get("ok", True) is True and not obj.get("truncated"), "返回异常 " + str(path))
    if "stable" in obj:
        s = obj["stable"]
        require(isinstance(s, dict) and s.get("ok") is True and not s.get("timeout"), "一致性失败")
    return obj


def extract(obj):
    txt = obj["netlist"]
    require(isinstance(txt, str), "缺网表正文")
    if "length" in obj:
        require(obj["length"] == len(txt.encode("utf-16-le")) // 2, "导出长度不符")
    return txt.encode("utf-8")


def readnet(path):
    raw = Path(path).read_bytes()
    if raw.lstrip(b'\xef\xbb\xbf \t\r\n').startswith(b'{'):
        return extract(unpack(path))
    return raw


def stamp(value):
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    require(dt.tzinfo is not None, "记录缺时区")
    return dt


def acquire(path, pins=None, folder=None, scope=None):
    payload = Path(path).read_bytes()
    data = facts(readnet(path), pins, folder, scope)
    require(Path(path).read_bytes()==payload,"取证时输入变化")
    if payload.lstrip(b'\xef\xbb\xbf \t\r\n').startswith(b'{'):
        raw = unpack(path)
        ids = data["identity"]
        if "before" in raw or "after" in raw:
            require(raw.get("before") and raw["before"] == raw.get("after")
                    and raw.get("uuid") == raw["before"], "导出期间目标变化")
        if ids and "schematic" in raw:
            require(raw["schematic"]==ids["schematic"] and raw["uuid"] in ids["pages"]
                    and sorted(raw["pageIds"])==sorted(ids["pages"]), "导出目标与页清单不符")
        if "time" in raw:
            stamp(raw["time"])
            data["export_time"]=raw["time"]
    return data


def digest(data):
    return hashlib.sha256(json.dumps(data, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":")).encode()).hexdigest()


def pages(folder, parts, scope):
    # Never use sheet titles as identities.
    root = Path(folder)
    all_pages = unpack(root / "pages.json")["pages"]
    require(isinstance(all_pages, list) and all_pages, "缺页面目录")
    parents = {p["parentSchematicUuid"] for p in all_pages}
    if not scope:
        require(len(parents) == 1, "多原理图需 --scope 指定目标原理图 UUID")
        scope = next(iter(parents))
    require(scope and scope in parents, "未知目标原理图")
    wanted = unique((p["uuid"], p.get("name", p["uuid"])) for p in all_pages
                    if p["parentSchematicUuid"] == scope)
    seen, pins, info = set(), {}, {}
    empty_instances, populated = {}, set()
    for path in sorted(list(root.glob("sheet_*.json")) + list(root.glob("page_*.json"))):
        obj = unpack(path)
        uid = obj["target"]
        require(obj.get("schematic",scope)==scope and uid in wanted and uid not in seen and obj["actual"] == uid
                and obj.get("after", uid) == uid, "错页、混板或重复页 " + str(uid))
        seen.add(uid)
        rows = obj["items"]
        require(isinstance(rows, list) and len(rows) == obj["count"], "页面条目缺失")
        ids = set()
        for c in rows:
            kind = c.get("componentType", c.get("compType"))
            ref = c.get("ref")
            if kind in ("netflag","netport","sheet","short_symbol") and not ref:
                continue
            require(ref in parts and c["id"] and c["id"] not in ids,
                    "未识别实例，核对页范围、非实体和装配 " + str(ref))
            ids.add(c["id"])
            for name, key in (("addIntoBom","Add into BOM"),("addIntoPcb","Convert to PCB")):
                val = c.get(name)
                if type(val) is bool and parts[ref].get(key, "").lower() in ("yes","no"):
                    require((parts[ref][key].lower() == "yes") == val, "装配属性冲突 "+ref+" "+key)
            # 2026-12-31: [] can be a mechanical part or a read failure.
            # Keep its identity for review; never manufacture an NC pin.
            require(isinstance(c.get("pins"), list), "缺脚数据 " + ref)
            if not c["pins"]:
                require(ref not in empty_instances and ref not in populated,
                        "空脚表与其他实例冲突 " + ref)
                empty_instances[ref] = dict(uuid=uid, instance=c["id"],
                                            unit=c.get("subPartName"), symbol=c.get("symbol"),
                                            footprint=c.get("footprint"))
                continue
            require(ref not in empty_instances, "空脚表与其他实例冲突 " + ref)
            populated.add(ref)
            for p in c["pins"]:
                num = p.get("number", p.get("pinNumber"))
                require(isinstance(num, (int, str)) and str(num).strip(), "缺脚号 "+ref)
                pin = ref+"-"+str(num).strip()
                require(pin not in pins, "重复脚，请按层次实例/单元核对 "+pin)
                pins[pin] = p.get("noConnected")
                info[pin] = dict(page=wanted[uid], uuid=uid, instance=c["id"],
                                 unit=c.get("subPartName"), name=p.get("name", p.get("pinName")),
                                 primitive=p.get("primitiveId"))
    require(seen == wanted.keys(), "漏页 "+str(sorted(wanted.keys()-seen)))
    identity = dict(schematic=scope, pages=wanted)
    if empty_instances:
        identity["empty_pin_instances"] = empty_instances
    return pins, info, identity


FIELDS = ("Value","Name","Manufacturer","Manufacturer Part","PARTTYPE","Supplier Part",
          "FOOTPRINT","Add into BOM","Convert to PCB")


def facts(raw, pins=None, folder=None, scope=None):
    parts, nets, members = parse(raw)
    info, identity = {}, {}
    if folder:
        pins, info, identity = pages(folder, parts, scope)
    if pins is not None:
        require(isinstance(pins, dict) and pins, "缺独立引脚表")
        for pin, marker in pins.items():
            ref, _, num = pin.partition("-")
            require(ref in parts and num and (marker is None or type(marker) is bool), "未知脚/NC值 "+pin)
            require(not (marker and pin in members), "NC 同时有网 "+pin)
        require(not (members.keys() - pins.keys()), "独立脚表缺网表成员")
        accounted = {p.partition("-")[0] for p in pins}
        accounted.update(identity.get("empty_pin_instances", {}))
        require(accounted == parts.keys(), "元件与独立脚表不闭合")
    raw_id = digest([parts, {k:sorted(v) for k,v in nets.items()}])
    counts = dict(parts=len(parts), nets=len(nets), members=len(members),
                  single=[k for k,v in nets.items() if len(v)==1],
                  empty=[k for k,v in nets.items() if not v],
                  bom_no=[k for k,v in parts.items() if v.get("Add into BOM","").lower()=="no"],
                  bom_unknown=[k for k,v in parts.items() if v.get("Add into BOM","").lower() not in ("yes","no")],
                  encoding_warning="\ufffd" in raw.decode("utf-8-sig"))
    if pins is not None:
        counts.update(pins=len(pins), nc=sum(v is True for v in pins.values()),
                      nc_unknown=[k for k,v in pins.items() if v is None],
                      floating=[k for k,v in pins.items() if v is False and k not in members])
    if "empty_pin_instances" in identity:
        counts["empty_pins_review"] = sorted(identity["empty_pin_instances"])
    return dict(snapshot=digest([raw_id,pins,info,identity]), net_id=raw_id,
                counts=counts, parts=parts, nets=nets, members=members,
                pins=pins, info=info, identity=identity)


def part(data, ref):
    require(ref in data["parts"], "未知位号 "+ref)
    attrs = data["parts"][ref]
    return {key:attrs.get(key) for key in FIELDS}


def endpoint(data, pin):
    require(pin in data["members"] or pin in (data["pins"] or {}), "没有此脚的证据 "+pin)
    net = data["members"].get(pin)
    return dict(pin=pin, net=net, nc=(data["pins"] or {}).get(pin),
                symbol=data["info"].get(pin), component=part(data,pin.partition("-")[0]))


def query(data, keys):
    rows = {}
    for key in keys:
        if key in data["parts"]:
            pins = [p for p in (data["pins"] or data["members"]) if p.partition("-")[0]==key]
            require(pins, "没有该元件的引脚记录 "+key)
        else:
            pins = [key]
        for p in pins:
            item = endpoint(data,p)
            item["members"] = data["nets"].get(item["net"],[])
            rows[p] = item
    return rows


def cell(v):
    if v is None:
        return "?"
    return str(v).replace("&","&amp;").replace("<","&lt;").replace(">","&gt;").replace(
        "|","&#124;").replace("\r"," ").replace("\n"," ").replace(chr(96),"&#96;")


def table(data):
    yield "# 工程连接核对表\n"
    yield "仅列当前工程记录。NC 是设计标记，BOM 记录不代表实物装配。"
    if data["pins"] is None:
        yield "仅有网表成员，未连脚和 NC 未覆盖。"
    for ref in data["counts"].get("empty_pins_review", []):
        yield "待复核 " + cell(ref) + " 的符号脚表为空，不能认定为机械件或正常。"
    yield "\n快照 "+data["snapshot"]+"\n"
    yield "|页|符号脚|脚名|网络|成员数|NC|Value|Name|厂商料号|C 号|封装|入 BOM|转 PCB|"
    yield "|"+"---|"*13
    for k in sorted(data["pins"] or data["members"]):
        obj = endpoint(data,k)
        s,c,n = obj["symbol"] or {},obj["component"],obj["net"]
        values = [s.get("page"),k,s.get("name"),n if n is not None else "无网",
                  len(data["nets"].get(n,[])),obj["nc"],c["Value"],c["Name"],
                  c["Manufacturer Part"] or c["PARTTYPE"],c["Supplier Part"],
                  c["FOOTPRINT"],c["Add into BOM"],c["Convert to PCB"]]
        yield "|"+"|".join(map(cell,values))+"|"


def diff(old, new):
    def delta(prev,cur):
        return {k: [prev.get(k),cur.get(k)] for k in sorted(prev.keys() | cur.keys())
                if prev.get(k) != cur.get(k) or (k in prev) != (k in cur)}
    changes = {}
    for k in old["parts"].keys() | new["parts"].keys():
        fields = delta(old["parts"].get(k,{}),new["parts"].get(k,{}))
        if fields:
            changes[k]=fields
    return dict(parts=changes, connections=delta(old["members"],new["members"]),
                empty_pin_instances=delta(old["identity"].get("empty_pin_instances", {}),
                                          new["identity"].get("empty_pin_instances", {})),
                networks=delta({k:sorted(v) for k,v in old["nets"].items()},
                               {k:sorted(v) for k,v in new["nets"].items()}),
                nc=delta(old["pins"],new["pins"]) if old["pins"] and new["pins"] else "未比较",
                pin_info=delta(old["info"],new["info"]) if old["info"] and new["info"] else "未比较")

def drc(data, paths):
    # Audit recorded detail only. Never infer execution from the existence of a file.
    ids=data["identity"]
    records, seen, verified = [], {}, []
    for path in paths:
        obj=unpack(path)
        uid=obj.get("uuid") or obj.get("before")
        require(isinstance(uid,str) and uid and obj.get("before",uid)==uid and
                obj.get("after",uid)==uid, "DRC 目标缺失或变化")
        if ids:
            require(uid in ids["pages"],"DRC 活动页不属目标")
        rows=obj.get("rows",obj.get("result"))
        require(isinstance(rows,list) and obj.get("detailed",True) is True, "DRC 缺完整明细")
        strict=obj.get("strictBool")
        require(strict is None or type(strict) is bool,"严格布尔格式异常")
        if "netlist" in obj:
            require(facts(extract(obj))["net_id"]==data["net_id"],"DRC 附网表与本版不符")
        if "snapshot" in obj:
            require(obj["snapshot"]==data["snapshot"],"DRC 快照不符")
        if "schematic" in obj and ids:
            require(obj["schematic"]==ids["schematic"],"DRC 原理图不符")
        if "pageIds" in obj and ids:
            require(sorted(obj["pageIds"])==sorted(ids["pages"]),"DRC 页面集合不符")
        tag=str(path)
        chronology = bool(obj.get("time") and data.get("export_time"))
        if chronology:
            require(stamp(obj["time"])>=stamp(data["export_time"]), "DRC 早于本版取证")
        verified.append(bool(ids and "netlist" in obj and "pageIds" in obj and "schematic" in obj
                             and obj.get("strict") is True and "stable" in obj and "after" in obj
                             and chronology and strict is not None))
        batch=[]
        for i,item in enumerate(rows):
            require(isinstance(item,dict),"未知 DRC 条目")
            kind={"warn":"warning","warning":"warning","error":"error","info":"info"}.get(item.get("type"))
            require(kind and item.get("rule"), "未知 DRC 类型或规则")
            pp=item.get("primitives",[])
            require(isinstance(pp,list) and all(isinstance(p,dict) for p in pp),"DRC 对象异常")
            # Only merge identical rows across different calls with unambiguous object identities.
            valid=pp and all(p.get("sheet") and p.get("primitiveId") for p in pp)
            norm=dict(item,primitives=sorted(pp,key=digest))
            key=digest(norm) if valid else tag+"#"+str(i)
            if key in batch:
                key=tag+"#"+str(i)
            batch.append(key)
            seen.setdefault(key,dict(kind=kind, detail=item, sources=[]))["sources"].append(tag)
        records.append(dict(source=tag,active=uid,time=obj.get("time"),strictBool=strict,
                            rows=len(rows),keys=sorted(batch)))
    kinds=Counter(v["kind"] for v in seen.values())
    consistent=len({tuple(r["keys"]) for r in records})==1
    bool_ok=all(r["strictBool"] is (not (kinds["warning"] or kinds["error"])) for r in records)
    return dict(errors=kinds["error"],warnings=kinds["warning"],info=kinds["info"],
                runs=records,details=list(seen.values()),consistent=consistent,
                linked=all(verified),boolean_agrees=bool_ok,
                empty_pins_review=data["counts"].get("empty_pins_review", []),
                needs_review=bool(seen or data["counts"].get("empty_pins_review"))
                             or not (consistent and all(verified) and bool_ok),
                scope="仅统计已提供明细。时间、规则、覆盖范围和原始证据须另核。")


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("netlist")
    sx=ap.add_mutually_exclusive_group()
    sx.add_argument("--pins")
    sx.add_argument("--pages")
    ap.add_argument("--scope")
    g=ap.add_mutually_exclusive_group()
    g.add_argument("--show",nargs="+")
    g.add_argument("--index",action="store_true")
    g.add_argument("--table",action="store_true")
    g.add_argument("--diff")
    g.add_argument("--drc",nargs="+")
    ap.add_argument("--old-pages")
    ap.add_argument("--old-scope")
    a=ap.parse_args()
    require(not a.scope or a.pages,"--scope 需 --pages")
    require(not a.old_pages or a.diff,"--old-pages 需 --diff")
    require(not a.old_scope or a.old_pages,"--old-scope 需 --old-pages")
    data=acquire(a.netlist, load(a.pins) if a.pins else None,a.pages,a.scope)
    status=2 if data["counts"].get("empty_pins_review") else 0
    if a.table:
        for line in table(data):
            print(line)
        return status
    result={k:data[k] for k in ("snapshot","net_id","counts","identity")}
    result["scope"]="工程事实，不能据此判电气合格或放行"
    if a.index:
        result.update(data)
    elif a.show:
        result["selected"]=query(data,a.show)
    elif a.diff:
        old=acquire(a.diff,folder=a.old_pages,scope=a.old_scope)
        if old["counts"].get("empty_pins_review"):
            status=2
        result["changes"]=diff(old,data)
    elif a.drc:
        result["drc"]=drc(data,a.drc)
        if result["drc"]["needs_review"]:
            status=2
    print(json.dumps(result,ensure_ascii=False))
    return status


if __name__=="__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        sys.exit(main())
    except (OSError,ValueError,TypeError,AttributeError,KeyError,IndexError) as exc:
        print("证据核对未完成",str(exc),file=sys.stderr)
        sys.exit(1)
