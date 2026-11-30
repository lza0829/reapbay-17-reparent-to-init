import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { 取 } from "../api.js";
import Table from "../Table.jsx";

export default function 收尸验() {
  const [v, setV] = useState(null);
  const [err, setErr] = useState("");
  const reload = () => 取("/收尸验").then(setV).catch((e) => setErr(String(e.message || e)));
  useEffect(() => {
    reload();
  }, []);
  const 摘要 = v
    ? [
        { 项: "valid", 值: String(v.valid) },
        { 项: "过继valid", 值: String(v.过继valid) },
        { 项: "口径", 值: v.口径 },
        { 项: "僵尸数", 值: v.僵尸数 },
        { 项: "待收数", 值: v.待收数 },
        { 项: "差异键数", 值: (v.差异键 || []).length },
      ]
    : [];
  const 幽灵 = (v?.幽灵僵尸无队 || []).map((x) => ({ 进程号: x }));
  const 多队 = (v?.队列无对应僵尸 || []).map((x) => ({ 进程号: x }));
  const 差异 = v?.差异键 || [];
  return (
    <div>
      <h1 className="题">收尸验</h1>
      <p className="述">
        核对僵尸态与收割队列同票：幽灵僵尸无队 / 队列无对应僵尸 → valid=false。
        错码、错父、无证钉父、父号漂移等静默归入「差异键」；打开差异键须能点回过继证据。
      </p>
      {err && <pre className="码">{err}</pre>}
      <div className="行">
        <button className="次" onClick={reload}>
          刷新
        </button>
      </div>
      <h2 className="节题">校验摘要</h2>
      <Table
        columns={[
          { key: "项", title: "项" },
          {
            key: "值",
            title: "值",
            className: (r) => (r.项 === "valid" || r.项 === "过继valid" ? (r.值 === "true" ? "通" : "拒") : ""),
          },
        ]}
        rows={摘要}
        empty="尚未校验"
      />
      <h2 className="节题">差异键</h2>
      <Table
        columns={[
          { key: "键", title: "键", className: () => "僵" },
          { key: "子进程号", title: "子进程号" },
          { key: "父进程号", title: "父进程号", render: (r) => r.父进程号 || "—" },
          {
            key: "过继证据",
            title: "过继证据",
            render: (r) =>
              r.证号 ? (
                <Link to={`/过继页?子进程号=${encodeURIComponent(r.子进程号)}`} style={{ color: "var(--violet)" }}>
                  回跳 {r.证号.slice(0, 8)}
                </Link>
              ) : (
                "—"
              ),
          },
          { key: "说明", title: "说明" },
        ]}
        rows={差异}
        empty="无差异"
      />
      <h2 className="节题">幽灵僵尸无队</h2>
      <Table columns={[{ key: "进程号", title: "进程号" }]} rows={幽灵} empty="无" />
      <h2 className="节题">队列无对应僵尸</h2>
      <Table columns={[{ key: "进程号", title: "进程号" }]} rows={多队} empty="无" />
    </div>
  );
}
