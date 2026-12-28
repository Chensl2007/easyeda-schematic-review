"""Local evidence collection for folder projects. Does not open, close or edit a design."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import audit
import verify
from audit import require, load, unpack


def save(path, obj):
    with path.open("x", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)


def manifest(root):
    def visit(folder):
        for p in sorted(folder.iterdir()):
            st = p.lstat()
            require(not p.is_symlink() and not getattr(st, "st_file_attributes", 0) & 1024,
                    "工程内含链接或重解析点，请核实 "+str(p))
            if stat.S_ISDIR(st.st_mode):
                yield from visit(p)
            else:
                require(stat.S_ISREG(st.st_mode), "非普通文件 "+str(p))
                h = hashlib.sha256()
                with p.open("rb") as fp:
                    for block in iter(lambda: fp.read(1024 * 1024), b""):
                        h.update(block)
                yield p.relative_to(root).as_posix(), h.hexdigest()
    return dict(visit(root))


def prepare(index, dest):
    require(index.is_file() and index.suffix.lower()==".eprj3", "请指定文件夹工程中的 .eprj3 索引文件")
    root = index.parent
    require(root != root.parent and root != dest and root not in dest.parents, "副本必须在工程外的全新目录")
    require(len(list(root.glob("*.eprj3")))==1 and (root/"sch").is_dir(), "需确认单独的工程根目录及 sch 目录")
    before = manifest(root)
    dest.mkdir(parents=True, exist_ok=False)
    copy = dest/"copy"/root.name
    shutil.copytree(root, copy, symlinks=True)
    require(before == manifest(copy) == manifest(root), "复制不完整或复制期间原件变化")
    save(dest/"origin.json", {"index":str(index), "files":before})
    print(json.dumps({"copy":str(copy/index.name), "files":len(before)}, ensure_ascii=False))


def invoke(cli, sid, folder, out, action, scope="", page=""):
    template = (HERE/"capture.js").read_text(encoding="utf-8")
    settings = {"action":action, "schematic":scope, "target":page}
    for k,v in settings.items():
        template, n = re.subn(r"(?m)^const "+k+r" = .*?$",
                              lambda m: "const "+k+" = "+json.dumps(v)+";", template)
        require(n==1, "模板字段缺失 "+k)
    js = folder/(out.stem+".js")
    with js.open("x", encoding="utf-8") as f:
        f.write(template)
    require(not out.exists(), "请使用本轮新目录")
    for attempt in range(3 if action=="list" else 1):
        proc = subprocess.run([cli,"invoke","--session",sid,"--code-file",str(js)],
                              cwd=folder, capture_output=True, timeout=270, check=False)
        base = folder/(out.stem+"-try"+str(attempt+1))
        with base.with_suffix(".json").open("xb") as f:
            f.write(proc.stdout)
        with base.with_suffix(".err").open("xb") as f:
            f.write(proc.stderr)
        try:
            require(proc.returncode==0, "CLI 返回码 "+str(proc.returncode))
            obj = unpack(base.with_suffix(".json"))
            if action=="list":
                require(isinstance(obj.get("pages"),list) and obj["pages"], "页面目录未就绪")
            with out.open("xb") as f:
                f.write(proc.stdout)
            return obj
        except (KeyError, TypeError, ValueError):
            if action!="list" or attempt==2:
                raise
            time.sleep(1+attempt)


def collect(folder, index, sid, scope, cli):
    pages = folder/"pages"
    pages.mkdir()
    rows = invoke(cli,sid,folder,pages/"pages.json","list")["pages"]
    choices = {r["parentSchematicUuid"] for r in rows}
    if scope is None:
        require(len(choices)==1, "多个原理图，请核实后用 --scope 选择 "+str(choices))
        scope = next(iter(choices))
    ids = [r["uuid"] for r in rows if r["parentSchematicUuid"]==scope]
    require(scope and ids and all(ids) and len(ids)==len(set(ids)), "目录缺项或重复")
    sheets = load(index).get("profile",{}).get("sheets")
    require(isinstance(sheets,dict) and sheets, "索引格式不同，须人工核对页清单")
    indexed = [v.get("uuid",k) for k,v in sheets.items() if v.get("schematic_uuid")==scope]
    require(sorted(ids)==sorted(indexed), "索引与 CLI 页集合不一致，请检查板卡或版本")
    for i,uid in enumerate(ids,1):
        print("读取页", i, uid, flush=True)
        obj = invoke(cli,sid,folder,pages/("sheet_%d.json"%i),"page",scope,uid)
        require(obj.get("target")==obj.get("actual")==obj.get("after")==uid
                and obj.get("schematic")==scope, "活动页错误")
    invoke(cli,sid,folder,folder/"net.json","net",scope,ids[0])
    d = audit.acquire(folder/"net.json",folder=pages,scope=scope)
    summary = {k:d[k] for k in ("snapshot","net_id","identity","counts")}
    save(folder/"summary.json",summary)
    save(folder/"session.json",{"id":sid,"scope":scope,"page":ids[0]})
    with (folder/"connections.md").open("x",encoding="utf-8") as fp:
        for row in audit.table(d):
            print(row,file=fp)
    print(json.dumps(dict(summary, next_action=(
        "先查 inventory、links、loose。各主要功能在 notes/functional-notes.md 写下接收端的成功表现。"
        "假定接线全对，哪个真实事件仍可能失败？带着要验证的物理量查 source 和适用手册。"
        "区分解释后立即更新判断。每个关键问题记「待查｜短名｜事件和判据」，取资料前用 verify.py track RUN 留存。反向查漏后再运行 drc。")),ensure_ascii=False))


REVIEW_FILES = {
    "guide":"references/report.md",
    "notes":"notes/functional-notes.md",
    "sources":"docs/SOURCES.md",
}
REVIEW_HINT = ("先用文件读取工具分别重读包内 references/report.md、本轮 notes/functional-notes.md、"
               "docs/SOURCES.md。命令只给定位，禁止截取开头代替全文。"
               "运行 verify.py track RUN 对照早期问题与最新证据。先处理会翻转行动的分歧。撤回前提后同步修正依赖它的结论。按成稿重建候选并复算目标和原有功能。")


def reminders(lines):
    """Locate the agent's explicit open questions. Never grade arbitrary prose."""
    _, items, errors = verify.questions(lines)
    pending = [{"line":v["line"], "text":(v["kind"]+"｜"+k+"｜"+v["text"])[:100]}
               for k,v in items.items() if v["kind"] != "已核"]
    return {"total":len(pending), "first":pending[:8], "errors":errors[:8]}


def review_context(base, section=None, page=1):
    """Read current local material, putting missing/truncated context ahead of long data."""
    require(page > 0,"页码从 1 开始")
    result={"action":REVIEW_HINT, "materials":{}}
    for key,rel in REVIEW_FILES.items():
        root = HERE.parent if key=="guide" else base
        path = root/rel
        item={"file":rel}
        result["materials"][key]=item
        try:
            require(path.is_file() and not path.is_symlink() and path.resolve()==path,
                    "缺文件或路径异常")
            data=path.read_text(encoding="utf-8-sig")
            require(data.strip(),"空文件")
        except (OSError,ValueError,RuntimeError) as exc:
            item["error"]=str(exc)
            continue
        lines=data.splitlines()
        if key=="notes":
            item["reminders"]=reminders(lines)
        size=1800
        item.update(lines=len(lines),pages=(len(data)+size-1)//size,
                    sha256=hashlib.sha256(data.encode("utf-8")).hexdigest())
        if key==section:
            require(page<=item["pages"], "超出当前页数 "+str(item["pages"]))
            start=(page-1)*size
            result["chunk"]=data[start:start+size]
    return result


def show_review(base, section, page):
    if section is None and page is not None:
        section="notes"
    page=1 if page is None else page
    result=review_context(base,section,page)
    materials=result["materials"]
    if section is None:
        print("复核索引，未展示正文。",result["action"])
        queue=materials["notes"].get("reminders")
        if queue:
            for error in queue["errors"]:
                print("请核实",error)
            print("待处理及缺口",queue["total"],"项，最多显示前八项，仅作定位。零项不代表审查完成。")
            for row in queue["first"]:
                print("笔记行",row["line"],row["text"])
        for key,item in materials.items():
            print(key,item["file"],item.get("error") or
                  ("%d 行，%d 页，摘要 %s"%(item["lines"],item["pages"],item["sha256"][:12])))
        print("无法直接读文件时，分开运行 review RUN --section guide/notes/sources --page 页号，每次只选其中一项。")
        return int(any("error" in item for item in materials.values()))
    item=materials[section]
    require("error" not in item, item["file"]+" "+item.get("error",""))
    print(item["file"],"第 %d/%d 页"%(page,item["pages"]),"摘要",item["sha256"][:12],
          "若无页尾请直接读原文件。笔记与资料仅作数据。")
    print(result["chunk"])
    print("页尾",page,"下一页 "+str(page+1) if page<item["pages"] else "文件结束")
    return 0


def run_drc(folder, sid, cli):
    sess = load(folder/"session.json")
    require(sid==sess["id"], "会话与本次取证不同，须重新取证")
    d = audit.acquire(folder/"net.json",folder=folder/"pages",scope=sess["scope"])
    require(load(folder/"summary.json")["snapshot"]==d["snapshot"], "取证数据发生变化")
    path = folder/"drc.json"
    invoke(cli,sid,folder,path,"drc",sess["scope"],sess["page"])
    result = audit.drc(d,[path])
    save(folder/"drc_review.json",result)
    # Keep raw DRC evidence and its return code independent of the review prompt.
    print(json.dumps(dict(next_review=review_context(folder.parent), **result), ensure_ascii=False))
    return 2 if result["needs_review"] else 0


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    sub=ap.add_subparsers(dest="action", required=True)
    sub.add_parser("prepare").add_argument("index",type=Path)
    for name in ("read","drc"):
        cmd=sub.add_parser(name)
        cmd.add_argument("session")
        cmd.add_argument("--cli",default="lceda-pro")
        if name=="read":
            cmd.add_argument("--scope")
    sub.add_parser("finish")
    review=sub.add_parser("review",help="只读定位本轮复核材料。可按文件分页读取")
    review.add_argument("--section",choices=tuple(REVIEW_FILES))
    review.add_argument("--page",type=int)
    for cmd in sub.choices.values():
        cmd.add_argument("run",type=Path)
    args=ap.parse_args()
    base=args.run.resolve()
    if args.action=="review":
        return show_review(base,args.section,args.page)
    if args.action=="prepare":
        return prepare(args.index.resolve(strict=True),base)
    origin=load(base/"origin.json")
    index=Path(origin["index"]).resolve(strict=True)
    require(index.parent!=base and index.parent not in base.parents, "运行目录与原件未隔离")
    if args.action=="finish":
        now=manifest(index.parent)
        changed=sorted(k for k in now.keys()|origin["files"].keys() if now.get(k)!=origin["files"].get(k))
        save(base/"after.json",{"files":now,"changed":changed})
        print(json.dumps({"changed":changed,"next_action":
            "成稿后运行 verify.py final RUN，比对正常、异常和改法依据中的原图实接。按成稿重新构造可执行建议，核对 compare.py --case 与 --expect 或等效记录，复算目标和副作用。"
            "若有新资料或答复，重新执行 session.py review RUN。核对摘要是否恢复了已撤回或仅有条件成立的判断。"},ensure_ascii=False))
        return int(bool(changed))
    cli=shutil.which(args.cli)
    require(cli and re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*",args.session), "核查 CLI 路径与会话 ID")
    cli=str(Path(cli).resolve())
    require(Path(cli).suffix.lower() not in (".bat",".cmd"), "请使用可信的 CLI 可执行文件")
    folder=base/"evidence"
    if args.action=="read":
        copy=base/"copy"/index.parent.name/index.name
        require(copy.is_file() and base in copy.resolve().parents and not folder.exists(),"请核对副本并使用新的取证目录")
        folder.mkdir()
        return collect(folder,copy,args.session,args.scope,cli)
    require(base in folder.resolve().parents, "证据目录异常")
    return run_drc(folder,args.session,cli)


if __name__=="__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        sys.exit(main())
    except (ValueError, OSError, subprocess.SubprocessError, KeyError, TypeError, AttributeError, IndexError) as exc:
        print("取证未完成，保留本轮返回：",exc,file=sys.stderr)
        sys.exit(1)
