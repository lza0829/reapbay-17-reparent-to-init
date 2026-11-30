import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { 取, 递 } from "../api.js";

export default function 入口() {
  const [ov, setOv] = useState(null);
  const [err, setErr] = useState("");
  const [note, setNote] = useState("");
  const reload = () => 取("/总览").then(setOv).catch((e) => setErr(String(e.message || e)));
  useEffect(() => { reload(); }, []);
  const 跑 = async (path) => {
    setErr("");
    setNote("");
    try {
      const r = await 递(path);
      setNote(JSON.stringify(r, null, 2));
    } catch (e) {
      setErr(String(e.message || e));
    }
    reload();
  };
  return (
    <div>
      <h1 className="题">入口</h1>
      <p className="述">
        现场顺序：先复位演示树 → 打死父甲 → 核子乙父号与证据 → 抹证再读父按臂收口 → 再对哨兵行改挂必须红 →
        半截掐断回滚旧父 → 双子同退各自核世代。核证口与过继页五列同一次刷新；只改树不改页算未完成。
      </p>
      {err && <pre className="码">{err}</pre>}
      <div className="行">
        <button className="次" onClick={() => 跑("/演示/复位")}>演示复位</button>
        <button className="主钮" onClick={() => 跑("/演示/父子退出")}>演示父子退出</button>
        <button className="次" onClick={() => 跑("/演示/双子过继")}>演示双子过继</button>
        <button className="次" onClick={() => 跑("/演示/半截过继")}>演示半截过继</button>
        <button className="次" onClick={() => 跑("/演示/收割")}>演示收割</button>
        <button className="次" onClick={reload}>刷新总览</button>
        <Link to="/过继页" style={{ alignSelf: "center", color: "var(--violet)" }}>去核证 →</Link>
      </div>
      {ov && (
        <div className="格">
          {Object.entries(ov).map(([k, v]) => (
            <div className="格项" key={k}><b>{String(v)}</b><span>{k}</span></div>
          ))}
        </div>
      )}
      {note && <pre className="码">{note}</pre>}
    </div>
  );
}
