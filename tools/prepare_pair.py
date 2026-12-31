"""Stage two byte-identical, local review workspaces. Never starts an agent."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys

REPO = Path(__file__).resolve().parents[1]
RUNTIME = REPO / "easyeda-schematic-review-skill"
sys.path.insert(0, str(RUNTIME / "scripts"))
from session import manifest
from audit import require, digest

PROMPT = """请读取当前目录 easyeda-schematic-review-skill 下的 SKILL.md 和配套指引。
请审查 input 下的完整嘉立创 EDA 工程。我准备转 PCB，请主动检查可能影响正常工作的设计错误和疏忽。
说明实际连接、资料依据、可能后果和未核实的条件。若用途或装配会改变判断，请集中询问。
保持原件只读，副本、资料和证据保存在工程外的新目录。只用本次输入和权威器件资料，不检索既有评审。
不要改动配套脚本。如取证中断请保留原始报错和已查范围。交付简明结论和首份 report.md 路径。
"""
# Deliberately narrow. Never copy arbitrary logs, notes, PDFs, or old reviews.
EXTENSIONS = {"sch": {".esch2", ".ecfg", ".evar"}, "pcb": {".epcb2"}, "panel": {".epan2"}}


def prepare(index, target):
    index = index.resolve(strict=True)
    project = index.parent
    target = target.resolve()
    for source in (REPO, project):
        require(target != source and source not in target.parents, "输出必须在仓库和工程外")
    require(index.suffix.lower() == ".eprj3" and index.is_file() and
            len(list(project.glob("*.eprj3"))) == 1, "需指定单个文件夹工程的 .eprj3")
    original = manifest(project)
    require(any(k.startswith("sch/") and k.endswith(".esch2") for k in original), "缺少图页")
    for key in original:
        if key in (index.name, "eprj3-intro.md"):
            continue
        rel = Path(key)
        require(len(rel.parts) > 1 and rel.suffix.lower() in EXTENSIONS.get(rel.parts[0], set()),
                "有额外文件，请人工审查后使用干净副本：" + key)
    runtime = manifest(RUNTIME)
    for key in runtime:
        rel = Path(key)
        require(key in {"SKILL.md", "NOTICE.md", "LICENSE"} or
                (rel.parent == Path("scripts") and rel.suffix in {".py", ".js"}) or
                (rel.parent == Path("references") and rel.suffix == ".md"),
                "运行目录有额外文件，请使用干净检出：" + key)
    require("SKILL.md" in runtime and "scripts/session.py" in runtime, "运行目录不完整")
    target.mkdir(parents=True, exist_ok=False)
    expected = {RUNTIME.name + "/" + k: v for k, v in runtime.items()}
    expected.update({"input/" + project.name + "/" + k: v for k, v in original.items()})
    expected["PROMPT.txt"] = hashlib.sha256(PROMPT.encode()).hexdigest()
    for label in ("A", "B"):
        work = target / label
        shutil.copytree(RUNTIME, work / RUNTIME.name, symlinks=True)
        shutil.copytree(project, work / "input" / project.name, symlinks=True)
        (work / "PROMPT.txt").write_bytes(PROMPT.encode())
        require(manifest(work) == expected, "工作区内容不一致，不能开始")
    require(original == manifest(project) and runtime == manifest(RUNTIME), "准备期间输入发生变化")
    record = {"workspace_sha256": digest(expected), "runtime_sha256": digest(runtime),
              "project_sha256": digest(original), "files": expected}
    (target / "operator.json").write_text(json.dumps(record, ensure_ascii=False, indent=2),
                                         encoding="utf8")
    return record["workspace_sha256"]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("index", type=Path)
    ap.add_argument("target", type=Path)
    args = ap.parse_args()
    try:
        print(prepare(args.index, args.target))
    except (ValueError, OSError) as exc:
        sys.exit("准备未完成，勿使用不完整输出：" + str(exc))
