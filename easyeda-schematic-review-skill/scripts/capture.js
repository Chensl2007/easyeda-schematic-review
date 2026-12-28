// EasyEDA Pro invoke --code-file. Put literal JSON values in the three settings of a COPY.
const action = "list"; // list | page | net | drc
const schematic = "";
const target = "";

const pages = await eda.dmt_Schematic.getAllSchematicPagesInfo();
if (!Array.isArray(pages) || !pages.length) throw Error("页面目录不可用");
if (action === "list") return JSON.stringify({pages});
const pageIds = pages.filter(x=>x.parentSchematicUuid===schematic).map(x=>x.uuid);
if (!schematic || !target || !pageIds.includes(target) || new Set(pageIds).size!==pageIds.length)
  throw Error("目标不在指定原理图内或目录有歧义");
if (!await eda.dmt_EditorControl.openDocument(target)) throw Error("页面未打开");
const current = async () => {
  const id = (await eda.dmt_SelectControl.getCurrentDocumentInfo())?.uuid;
  if (id !== target) throw Error("活动页不匹配");
  return id;
};
const actual = await current();
if (action==="page") {
  const rows = await eda.sch_PrimitiveComponent.getAll(undefined,false);
  if (!Array.isArray(rows)) throw Error("元件列表无效");
  const items = [];
  for (const c of rows) {
    const id=c.getState_PrimitiveId?.() ?? c.primitiveId ?? c.id;
    if (!id) throw Error("无实例 ID");
    const ref=c.getState_Designator?.() ?? c.designator ?? c.property?.Designator;
    const pins=await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(id);
    items.push({id,ref:ref??null,componentType:c.getState_ComponentType?.()??c.componentType,
      subPartName:c.getState_SubPartName?.(),addIntoBom:c.getState_AddIntoBom?.(),
      addIntoPcb:c.getState_AddIntoPcb?.(),symbol:c.getState_Symbol?.(),
      footprint:c.getState_Footprint?.(),pins:Array.isArray(pins)?pins.map(p=>({
        number:p.pinNumber??null,name:p.pinName??null,noConnected:p.noConnected??null,
        x:p.x,y:p.y,primitiveId:p.primitiveId})):null});
  }
  return JSON.stringify({schematic,target,actual,after:await current(),count:items.length,items});
}
if (!["net","drc"].includes(action)) throw Error("未知操作");
const stable=await eda.sch_Document.waitForAllDocsConsistent({timeoutMs:180000});
if (stable?.ok!==true || stable.timeout) throw Error("画布尚未一致");
const before=await current();
const result={schematic,pageIds,stable,before,uuid:before,time:new Date().toISOString()};
if (action==="drc") {
  result.strict=true;
  result.rows=await eda.sch_Drc.check(true,false,true);
  await current();
  result.detailed=Array.isArray(result.rows);
  try {
    const value=await eda.sch_Drc.check(true,false,false);
    if (typeof value==="boolean") result.strictBool=value;
    else result.boolNote="布尔重载不可用";
  } catch(e) {result.boolNote=String(e);}
  await current();
}
const netlist=await eda.sch_Netlist.getNetlist("Protel2");
if (typeof netlist!=="string" || !netlist.trim()) throw Error("缺网表");
return JSON.stringify({...result,after:await current(),length:netlist.length,netlist});
