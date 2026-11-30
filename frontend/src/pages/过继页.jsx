import React, { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { 取, 递 } from "../api.js";
import Table from "../Table.jsx";

export default function 过继页() {
  const [params] = useSearchParams();
  const [v, setV] = useState(null);
  const [核, set核] = useState(null);
  const [焦点, set焦点] = useState(params.get("子进程号") || "");
  const [err, setErr] = useState("");
  const [msg, setMsg] = useState("");

  // 过继页五列与核证口同一次刷新：一次请求取视图，再取该子核证。
  const 刷新 = async (子 = 焦点) => {
    setErr("");
    try {
      const view = await 取("/过继视图");
      setV(view);
      if (子) {
        try {
          set核(await 取("/过继核证?子进程号=" + encodeURIComponent(子)));
        } catch (e) {
          set核({ 错误: String(e.message || e) });
        }
      }
    } catch (e) {
      setErr(String(e.message || e));
    }
  };
  useEffect(() => {
    const 子 = params.get("子进程号") || "";
    set焦点(子);
    刷新(子);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const 选 = (pid) => {
    set焦点(pid);
    刷新(pid);
  };

  const 抹 = async (r) => {
    if (!r.证号) return;
    try {
      await 递("/过继/抹证", { 证号: r.证号 });
      setMsg(`已抹证 ${r.证号}（子 ${r.子进程号}）`);
    } catch (e) {
      setMsg(String(e.message || e));
    }
    await 刷新(r.子进程号);
  };

  const 改挂 = async () => {
    if (!焦点) return;
    try {
      const r = await 递("/过继/改挂", { 子进程号: 焦点 });
      setMsg(`改挂成功：${r.子进程号} → 哨兵，证号 ${r.证号}`);
    } catch (e) {
      setMsg("改挂失败闭：" + String(e.message || e));
    }
    await 刷新(焦点);
  };

  const 行集 = v?.行 || [];
  const 五列 = [
    { key: "子进程号", title: "子进程号", render: (r) => <button className="次" onClick={() => 选(r.子进程号)}>{r.子进程号}</button> },
    { key: "新父", title: "新父" },
    { key: "旧父时间线", title: "旧父时间线" },
    { key: "世代摘要", title: "世代摘要" },
    { key: "证据态", title: "证据态", className: (r) => (r.证据态 === "在证" ? "通" : r.证据态 === "已抹" ? "拒" : "僵") },
    { key: "哨兵灯", title: "哨兵灯", className: (r) => (r.哨兵灯 === "亮" ? "跑" : "僵") },
    {
      key: "操作",
      title: "操作",
      render: (r) => (
        <span className="行" style={{ margin: 0 }}>
          <button className="次" onClick={() => 选(r.子进程号)}>核证</button>
          <button className="次" onClick={() => 抹(r)} disabled={!r.证号 || r.证据态 === "已抹"}>抹证</button>
        </span>
      ),
    },
  ];
  const 五行 = (核 && !核.错误 ? [
    { 项: "子进程号", 值: 核.子进程号 },
    { 项: "父进程号", 值: String(核.父进程号 ?? "—") },
    { 项: "过继证据", 值: 核.过继证据 ? `${核.过继证据.证号}（${核.过继证据.证据态}，可核=${核.过继证据.可核}）` : "无证" },
    { 项: "世代摘要", 值: 核.世代摘要 },
    { 项: "核对位", 值: 核.核对位 },
  ] : []);

  return (
    <div>
      <h1 className="题">过继页</h1>
      <p className="述">
        五列同源（新父 / 旧父时间线 / 世代摘要 / 证据态 / 哨兵灯）与核证五字段同一次刷新；只改树不改页算未完成。
        读父按过继同笔臂收口：证据缺失或已抹即整拒，父号仍钉哨兵、禁漂回旧父。
      </p>
      {err && <pre className="码">{err}</pre>}
      {msg && <pre className="码">{msg}</pre>}
      <div className="行">
        <button className="次" onClick={() => 刷新()}>刷新（视图 + 核证同次）</button>
        <input value={焦点} onChange={(e) => set焦点(e.target.value)} placeholder="子进程号" />
        <button className="主钮" onClick={() => 刷新(焦点)}>取核证</button>
        <button className="次" onClick={改挂} disabled={!焦点}>对哨兵改挂</button>
      </div>
      {v && (
        <p className="述">
          哨兵号 {v.哨兵号} · 展示名「{v.哨兵展示名}」· 名可核 {String(v.哨兵名可核)} · 算法 {v.算法} · 刷新时 {v.刷新时}
        </p>
      )}
      <h2 className="节题">过继五列</h2>
      <Table columns={五列} rows={行集} empty="尚无过继行" />
      <h2 className="节题">核证五字段（本子：{焦点 || "—"}）</h2>
      <Table columns={[{ key: "项", title: "项" }, { key: "值", title: "值", className: (r) => (r.项 === "核对位" ? (r.值 === "通过" ? "通" : "拒") : "") }]} rows={五行} empty={核?.错误 || "选择子进程号取核证"} />
    </div>
  );
}
