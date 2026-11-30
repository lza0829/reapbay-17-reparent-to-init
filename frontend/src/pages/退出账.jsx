import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { 取, 递 } from "../api.js";
import Table from "../Table.jsx";

export default function 退出账() {
  const [rows, setRows] = useState([]);
  const [pid, setPid] = useState("10");
  const [err, setErr] = useState("");
  const reload = () => 取("/退出账").then(setRows).catch((e) => setErr(String(e.message || e)));
  useEffect(() => {
    reload();
  }, []);
  return (
    <div>
      <h1 className="题">退出账</h1>
      <p className="述">
        标记退出同票写入退出账，进程态切僵尸并入收割队列；其运行中的子进程过继到哨兵并同笔落证。
        退出账行可回跳过继证据（见「过继回跳」列），但仅作回跳，不充当唯一钉父真相。
      </p>
      {err && <pre className="码">{err}</pre>}
      <div className="行">
        <input value={pid} onChange={(e) => setPid(e.target.value)} placeholder="进程号" />
        <button className="主钮" onClick={() => 递("/退出账/标记", { 进程号: pid, 退出码: 0 }).then(reload)}>
          标记退出
        </button>
        <button className="次" onClick={reload}>
          刷新
        </button>
      </div>
      <Table
        columns={[
          { key: "账号", title: "账号" },
          { key: "进程号", title: "进程号" },
          { key: "退出码", title: "退出码" },
          { key: "退出时", title: "退出时" },
          {
            key: "过继回跳",
            title: "过继回跳",
            render: (r) =>
              (r.过继回跳 || []).length === 0 ? (
                "—"
              ) : (
                <span>
                  {r.过继回跳.map((x) => (
                    <Link key={x.证号} to={`/过继页?子进程号=${encodeURIComponent(x.子进程号)}`} style={{ color: "var(--violet)", marginRight: "0.5rem" }}>
                      {x.子进程号}·{x.证号.slice(0, 6)}·{x.证据态}
                    </Link>
                  ))}
                </span>
              ),
          },
          { key: "说明", title: "说明", render: (r) => r.说明 || "—" },
        ]}
        rows={rows}
      />
    </div>
  );
}
