import React, { useEffect, useState } from "react";
import { 取, 递 } from "../api.js";
import Table from "../Table.jsx";

export default function 进程树() {
  const [rows, setRows] = useState([]);
  const [err, setErr] = useState("");
  const reload = () => 取("/进程树").then(setRows).catch((e) => setErr(String(e.message || e)));
  useEffect(() => {
    reload();
  }, []);
  const 加 = async () => {
    const n = String(Math.floor(Math.random() * 900) + 100);
    await 递("/进程树", { 进程号: n, 名: "demo-" + n, 父进程号: "1" });
    reload();
  };
  return (
    <div>
      <h1 className="题">进程树</h1>
      <p className="述">
        哨兵进程号固定为 1。父退出后运行中的子进程自动过继到哨兵，改父与过继证据同笔落成。
        父号列与核证父号同一次读取、同跳变：灯亮则核证父号为哨兵，灯灭而父号显示哨兵即为缺证。
      </p>
      {err && <pre className="码">{err}</pre>}
      <div className="行">
        <button className="主钮" onClick={加}>
          登记演示进程
        </button>
        <button className="次" onClick={reload}>
          刷新
        </button>
      </div>
      <Table
        columns={[
          { key: "进程号", title: "进程号" },
          { key: "名", title: "名" },
          { key: "父进程号", title: "父进程号", render: (r) => r.父进程号 || "—" },
          { key: "核证父号", title: "核证父号", render: (r) => r.核证父号 || "—" },
          {
            key: "哨兵灯",
            title: "哨兵灯",
            className: (r) => (r.哨兵灯 === "亮" ? "跑" : "僵"),
          },
          {
            key: "态",
            title: "态",
            className: (r) => (r.态 === "僵尸" ? "僵" : r.态 === "已收" ? "收" : "跑"),
          },
          { key: "信号掩码", title: "信号掩码", render: (r) => r.信号掩码 || "∅" },
          { key: "入树时", title: "入树时" },
          { key: "更新时", title: "更新时" },
        ]}
        rows={rows}
      />
    </div>
  );
}
