"""进程信号收尸 —— 口径：收割队列表为唯一真相（真 H3 表臂默认）。

硬约束：
1. 退出必须同票落退出账；态切为僵尸直至收割；
2. 收割必须写收尸账并清僵尸态；半截失败闭；
3. 孤儿过继到哨兵进程号 `1` 须可解释、可核证；
4. 同进程并发退出与收割经 BEGIN IMMEDIATE 串行。

过继钉父（本特性）：
- 过继与过继证据同笔落成（同一事务），父号改动与 `过继证` 行生死同票；
- 每个子进程「只留一侧」证据（`过继证.子进程号` 唯一），双父解释即破；
- 过继哈希输入 = `旧父号|子进程号|哨兵`，算法名随证入核证；
- 哨兵展示名锁死「哨兵」二字，别名冒充整拒；
- 哨兵行禁止被改挂；同子并发改挂只许一笔成功，其余失败闭；
- 半截掐断整笔回滚，父号回到旧值；
- 抹证后「读父」按**过继同笔臂**收口：整拒，父号仍钉哨兵、禁漂回旧父。
"""

from __future__ import annotations

import hashlib
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone

__all__ = [
    "口径名",
    "哨兵号",
    "哨兵展示名",
    "过继算法",
    "初始化",
    "事务",
    "现在",
    "登记进程",
    "投递信号",
    "标记退出",
    "收割僵尸",
    "过继孤儿",
    "改挂过继",
    "抹证",
    "读父",
    "核证",
    "过继视图",
    "进程树行",
    "退出账带回跳",
    "校验收尸",
    "总览",
    "演示复位",
]

口径名 = "收割队列表"

哨兵号 = "1"
哨兵展示名 = "哨兵"
过继算法 = "sha256"

# 仅供夹具掐断：设为 "过继更新后" 时，父号已改、证据未落即抛错，整笔回滚。
半截注入点: str | None = None


def 现在() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class 收尸异常(Exception):
    def __init__(self, 消息: str, 详情: dict | None = None):
        super().__init__(消息)
        self.详情 = 详情 or {}


@contextmanager
def 事务(c: sqlite3.Connection):
    try:
        c.execute("BEGIN IMMEDIATE")
    except sqlite3.OperationalError as e:
        raise 收尸异常(f"并发写失败闭：{e}") from e
    try:
        yield
        c.execute("COMMIT")
    except BaseException:
        try:
            c.execute("ROLLBACK")
        except sqlite3.Error:
            pass
        raise


def 初始化(c: sqlite3.Connection) -> None:
    c.execute(
        "CREATE TABLE IF NOT EXISTS 收割队列 ("
        "编号 INTEGER PRIMARY KEY AUTOINCREMENT, "
        "僵尸进程号 TEXT NOT NULL UNIQUE, "
        "入队时 TEXT NOT NULL, "
        "状态 TEXT NOT NULL DEFAULT '待收')"
    )
    # 过继证据：一子一证（只留一侧），世代与旧父时间线同票累积。
    c.execute(
        "CREATE TABLE IF NOT EXISTS 过继证 ("
        "证号 TEXT PRIMARY KEY, "
        "子进程号 TEXT NOT NULL UNIQUE, "
        "旧父号 TEXT NOT NULL, "
        "新父号 TEXT NOT NULL DEFAULT '1', "
        "旧父线 TEXT NOT NULL DEFAULT '', "
        "世代 INTEGER NOT NULL DEFAULT 1, "
        "算法 TEXT NOT NULL, "
        "哈希 TEXT NOT NULL, "
        "证据态 TEXT NOT NULL DEFAULT '在证', "
        "落证时 TEXT NOT NULL)"
    )
    c.execute("CREATE INDEX IF NOT EXISTS 过继证_旧父 ON 过继证(旧父号)")
    c.execute(
        "INSERT OR IGNORE INTO 进程树(进程号,父进程号,名,态,信号掩码,入树时,更新时) "
        "VALUES('1','','哨兵','运行','','1970-01-01T00:00:00Z','1970-01-01T00:00:00Z')"
    )


# ---------------------------------------------------------------- 证据基元


def 过继哈希(旧父号: str, 子进程号: str, 新父号: str = 哨兵号) -> str:
    """过继哈希输入：旧父号 | 子进程号 | 哨兵。"""
    return hashlib.sha256(f"{旧父号}|{子进程号}|{新父号}".encode("utf-8")).hexdigest()


def _证行(c: sqlite3.Connection, 子进程号: str):
    return c.execute("SELECT * FROM 过继证 WHERE 子进程号=?", (子进程号,)).fetchone()


def _哨兵名(c: sqlite3.Connection):
    r = c.execute("SELECT 名 FROM 进程树 WHERE 进程号=?", (哨兵号,)).fetchone()
    return r["名"] if r else None


def _哨兵名可核(c: sqlite3.Connection) -> bool:
    return _哨兵名(c) == 哨兵展示名


def _证可核(证) -> bool:
    if 证 is None or 证["证据态"] != "在证":
        return False
    if 证["算法"] != 过继算法:
        return False
    return 证["哈希"] == 过继哈希(证["旧父号"], 证["子进程号"])


def _世代摘要(证) -> str:
    if 证 is None:
        return "无证"
    return f"第{int(证['世代'])}代｜{证['旧父线'] or '—'}"


def _哨兵灯(进程行, 证, 哨可核: bool) -> bool:
    return (
        进程行["父进程号"] == 哨兵号
        and 进程行["态"] == "运行"
        and _证可核(证)
        and 证["新父号"] == 哨兵号
        and 哨可核
    )


def _证据态(进程行, 证, 哨可核: bool) -> str:
    if 进程行["父进程号"] != 哨兵号:
        return "父号漂移" if 证 is not None else "未过继"
    if 证 is None:
        return "无证"
    if 证["证据态"] != "在证":
        return "已抹"
    if not _证可核(证):
        return "不可核"
    if not 哨可核:
        return "别名冒充"
    return "在证"


def _过继一笔(c: sqlite3.Connection, 子进程号: str, 旧父号: str, ts: str) -> str:
    """在调用方事务内：改父号 + 落证据，同笔落成。"""
    if 子进程号 == 哨兵号:
        raise 收尸异常("哨兵行禁止被改挂")
    p = c.execute("SELECT * FROM 进程树 WHERE 进程号=?", (子进程号,)).fetchone()
    if p is None:
        raise 收尸异常("进程不在树")
    if p["态"] in ("僵尸", "已收"):
        raise 收尸异常("僵尸/已收不可过继")
    if not _哨兵名可核(c):
        raise 收尸异常("哨兵展示名非『哨兵』二字，别名冒充整拒")
    if p["父进程号"] == 哨兵号 or 旧父号 == 哨兵号:
        raise 收尸异常("已在哨兵，拒重复过继")
    if p["父进程号"] != 旧父号:
        raise 收尸异常("父号已漂移，失败闭")
    cur = c.execute(
        "UPDATE 进程树 SET 父进程号=?, 更新时=? WHERE 进程号=? AND 父进程号=?",
        (哨兵号, ts, 子进程号, 旧父号),
    )
    if cur.rowcount != 1:
        raise 收尸异常("父号条件更新失败闭")
    if 半截注入点 == "过继更新后":
        raise 收尸异常("半截掐断：父号已改、证据未落（整笔回滚）")
    return _落证(c, 子进程号, 旧父号, ts)


def _落证(c: sqlite3.Connection, 子进程号: str, 旧父号: str, ts: str) -> str:
    """写/续过继证据：一子一证，旧父线累加、世代累加。"""
    旧证 = _证行(c, 子进程号)
    线 = 旧父号 if 旧证 is None or not 旧证["旧父线"] else 旧证["旧父线"] + "→" + 旧父号
    世代 = 1 if 旧证 is None else int(旧证["世代"]) + 1
    证号 = "AD-" + uuid.uuid4().hex[:10]
    c.execute(
        "INSERT INTO 过继证(证号,子进程号,旧父号,新父号,旧父线,世代,算法,哈希,证据态,落证时) "
        "VALUES(?,?,?,?,?,?,?,?, '在证', ?) "
        "ON CONFLICT(子进程号) DO UPDATE SET "
        "证号=excluded.证号, 旧父号=excluded.旧父号, 新父号=excluded.新父号, "
        "旧父线=excluded.旧父线, 世代=excluded.世代, 算法=excluded.算法, "
        "哈希=excluded.哈希, 证据态='在证', 落证时=excluded.落证时",
        (
            证号,
            子进程号,
            旧父号,
            哨兵号,
            线,
            世代,
            过继算法,
            过继哈希(旧父号, 子进程号),
            ts,
        ),
    )
    return 证号


def _生证(c: sqlite3.Connection, 子进程号: str, ts: str) -> str:
    """出生即钉父：直接登记在哨兵下的子进程写「出生」证，维持哨兵父必有可核证。"""
    旧父号 = "出生"
    证号 = "AD-" + uuid.uuid4().hex[:10]
    c.execute(
        "INSERT INTO 过继证(证号,子进程号,旧父号,新父号,旧父线,世代,算法,哈希,证据态,落证时) "
        "VALUES(?,?,?,?,?,?,?,?, '在证', ?) "
        "ON CONFLICT(子进程号) DO UPDATE SET "
        "证号=excluded.证号, 旧父号=excluded.旧父号, 新父号=excluded.新父号, "
        "旧父线=excluded.旧父线, 世代=excluded.世代, 算法=excluded.算法, "
        "哈希=excluded.哈希, 证据态='在证', 落证时=excluded.落证时",
        (证号, 子进程号, 旧父号, 哨兵号, 旧父号, 1, 过继算法, 过继哈希(旧父号, 子进程号), ts),
    )
    return 证号


# ---------------------------------------------------------------- 写入口


def 登记进程(c: sqlite3.Connection, 进程号: str, 名: str, 父进程号: str = "1") -> dict:
    ts = 现在()
    if 进程号 == "1":
        raise 收尸异常("哨兵进程号保留")
    父 = c.execute("SELECT 进程号,态 FROM 进程树 WHERE 进程号=?", (父进程号,)).fetchone()
    if 父 is None:
        raise 收尸异常(f"父进程 {父进程号} 不存在")
    if 父["态"] in ("僵尸", "已收"):
        raise 收尸异常(f"父进程 {父进程号} 态={父['态']} 不可挂子")
    旧 = c.execute("SELECT 1 FROM 进程树 WHERE 进程号=?", (进程号,)).fetchone()
    if 旧:
        raise 收尸异常(f"进程号 {进程号} 已在树")
    with 事务(c):
        c.execute(
            "INSERT INTO 进程树(进程号,父进程号,名,态,信号掩码,入树时,更新时) VALUES(?,?,?,'运行','',?,?)",
            (进程号, 父进程号, 名, ts, ts),
        )
        # 出生即钉父：直接挂哨兵的进程同笔写出生证
        证号 = _生证(c, 进程号, ts) if 父进程号 == 哨兵号 else None
    return {"ok": True, "进程号": 进程号, "父进程号": 父进程号, "证号": 证号}


def 投递信号(c: sqlite3.Connection, 目标进程号: str, 信号名: str) -> dict:
    ts = 现在()
    p = c.execute("SELECT * FROM 进程树 WHERE 进程号=?", (目标进程号,)).fetchone()
    if p is None:
        raise 收尸异常(f"目标 {目标进程号} 不在树")
    if p["态"] in ("僵尸", "已收"):
        raise 收尸异常(f"目标态={p['态']} 拒投递")
    掩 = (p["信号掩码"] or "").split(",") if p["信号掩码"] else []
    掩 = [x for x in 掩 if x]
    if 信号名 in 掩 and 信号名 not in ("SIGKILL", "SIGSTOP"):
        令号 = "SIG-" + uuid.uuid4().hex[:10]
        with 事务(c):
            c.execute(
                "INSERT INTO 信号廊(令号,目标进程号,信号名,状态,投递时,说明) VALUES(?,?,?,'掩码忽略',?,?)",
                (令号, 目标进程号, 信号名, ts, "命中掩码"),
            )
        return {"ok": True, "令号": 令号, "状态": "掩码忽略"}
    令号 = "SIG-" + uuid.uuid4().hex[:10]
    with 事务(c):
        c.execute(
            "INSERT INTO 信号廊(令号,目标进程号,信号名,状态,投递时,说明) VALUES(?,?,?,'已投递',?,?)",
            (令号, 目标进程号, 信号名, ts, ""),
        )
        c.execute("UPDATE 进程树 SET 更新时=? WHERE 进程号=?", (ts, 目标进程号))
    return {"ok": True, "令号": 令号, "状态": "已投递"}


def 标记退出(c: sqlite3.Connection, 进程号: str, 退出码: int = 0) -> dict:
    ts = 现在()
    if 进程号 == "1":
        raise 收尸异常("哨兵不可退出")
    p = c.execute("SELECT * FROM 进程树 WHERE 进程号=?", (进程号,)).fetchone()
    if p is None:
        raise 收尸异常(f"进程 {进程号} 不在树")
    if p["态"] == "已收":
        raise 收尸异常("已收进程不可再退出")
    if p["态"] == "僵尸":
        raise 收尸异常("已是僵尸")
    账号 = "EX-" + uuid.uuid4().hex[:10]
    with 事务(c):
        c.execute(
            "UPDATE 进程树 SET 态='僵尸', 更新时=? WHERE 进程号=?",
            (ts, 进程号),
        )
        c.execute(
            "INSERT INTO 退出账(账号,进程号,退出码,退出时,说明) VALUES(?,?,?,?,?)",
            (账号, 进程号, int(退出码), ts, ""),
        )
        c.execute(
            "INSERT INTO 收割队列(僵尸进程号,入队时,状态) VALUES(?,?, '待收')",
            (进程号, ts),
        )
        # 运行中的子进程过继到哨兵 —— 改父与证据同笔落成
        kids = c.execute(
            "SELECT 进程号,父进程号 FROM 进程树 WHERE 父进程号=? AND 态='运行'",
            (进程号,),
        ).fetchall()
        过继证 = []
        for k in kids:
            过继证.append(_过继一笔(c, k["进程号"], 进程号, ts))
    return {
        "ok": True,
        "账号": 账号,
        "进程号": 进程号,
        "态": "僵尸",
        "过继数": len(kids),
        "过继证": 过继证,
    }


def 收割僵尸(c: sqlite3.Connection, 僵尸进程号: str, 收割方: str | None = None) -> dict:
    ts = 现在()
    p = c.execute("SELECT * FROM 进程树 WHERE 进程号=?", (僵尸进程号,)).fetchone()
    if p is None:
        raise 收尸异常(f"进程 {僵尸进程号} 不在树")
    if p["态"] != "僵尸":
        raise 收尸异常(f"态={p['态']} 非僵尸，拒收割")
    q = c.execute(
        "SELECT * FROM 收割队列 WHERE 僵尸进程号=? AND 状态='待收'",
        (僵尸进程号,),
    ).fetchone()
    if q is None:
        raise 收尸异常("收割队列无待收行，失败闭")
    谁 = 收割方 or (p["父进程号"] or "1")
    收号 = "RP-" + uuid.uuid4().hex[:10]
    with 事务(c):
        c.execute(
            "UPDATE 进程树 SET 态='已收', 更新时=? WHERE 进程号=?",
            (ts, 僵尸进程号),
        )
        c.execute(
            "UPDATE 收割队列 SET 状态='已收' WHERE 僵尸进程号=? AND 状态='待收'",
            (僵尸进程号,),
        )
        c.execute(
            "INSERT INTO 收尸账(收号,僵尸进程号,收割方,收割时,说明) VALUES(?,?,?,?,?)",
            (收号, 僵尸进程号, 谁, ts, ""),
        )
    return {"ok": True, "收号": 收号, "僵尸进程号": 僵尸进程号, "收割方": 谁}


def 过继孤儿(c: sqlite3.Connection, 进程号: str, 新父: str = 哨兵号) -> dict:
    """显式过继口：只允许过继到哨兵。"""
    ts = 现在()
    if 新父 != 哨兵号:
        raise 收尸异常("只允许过继到哨兵")
    if 进程号 == 哨兵号:
        raise 收尸异常("哨兵行禁止被改挂")
    with 事务(c):
        p = c.execute("SELECT * FROM 进程树 WHERE 进程号=?", (进程号,)).fetchone()
        if p is None:
            raise 收尸异常("进程不在树")
        旧父 = p["父进程号"]
        证号 = _过继一笔(c, 进程号, 旧父, ts)
    return {"ok": True, "进程号": 进程号, "父进程号": 哨兵号, "证号": 证号}


def 改挂过继(c: sqlite3.Connection, 子进程号: str, 期望旧父: str | None = None) -> dict:
    """改挂到哨兵。同子并发改挂：IMMEDIATE 串行 + 父号前置条件，只许一笔成功。"""
    ts = 现在()
    if 子进程号 == 哨兵号:
        raise 收尸异常("哨兵行禁止被改挂")
    try:
        with 事务(c):
            p = c.execute("SELECT * FROM 进程树 WHERE 进程号=?", (子进程号,)).fetchone()
            if p is None:
                raise 收尸异常("进程不在树")
            if 期望旧父 is not None and p["父进程号"] != 期望旧父:
                raise 收尸异常("期望旧父不符，并发改挂失败闭")
            旧父 = p["父进程号"]
            证号 = _过继一笔(c, 子进程号, 旧父, ts)
    except sqlite3.OperationalError as e:
        raise 收尸异常(f"并发改挂失败闭：{e}") from e
    return {
        "ok": True,
        "子进程号": 子进程号,
        "父进程号": 哨兵号,
        "证号": 证号,
        "旧父号": 旧父,
    }


def 抹证(c: sqlite3.Connection, 子进程号: str | None = None, 证号: str | None = None) -> dict:
    ts = 现在()
    with 事务(c):
        if 证号:
            证 = c.execute("SELECT * FROM 过继证 WHERE 证号=?", (证号,)).fetchone()
        elif 子进程号:
            证 = _证行(c, 子进程号)
        else:
            raise 收尸异常("抹证须给子进程号或证号")
        if 证 is None:
            raise 收尸异常("无过继证据可抹")
        c.execute("UPDATE 过继证 SET 证据态='已抹' WHERE 证号=?", (证["证号"],))
        子 = 证["子进程号"]
    进程行 = c.execute("SELECT * FROM 进程树 WHERE 进程号=?", (子,)).fetchone()
    return {
        "ok": True,
        "证号": 证["证号"],
        "子进程号": 子,
        "证据态": "已抹",
        "父进程号": 进程行["父进程号"] if 进程行 else None,
        "抹证时": ts,
    }


# ---------------------------------------------------------------- 读取口


def 核证(c: sqlite3.Connection, 子进程号: str) -> dict:
    """核证五字段：子进程号、父进程号、过继证据、世代摘要、核对位。"""
    p = c.execute("SELECT * FROM 进程树 WHERE 进程号=?", (子进程号,)).fetchone()
    if p is None:
        raise 收尸异常("进程不在树")
    哨可核 = _哨兵名可核(c)
    证 = _证行(c, 子进程号)
    原因: list[str] = []
    if 子进程号 == 哨兵号:
        核对位 = "不核"
        原因.append("哨兵本尊，非过继子；" + ("展示名锁死" if 哨可核 else "展示名被别名冒充"))
        灯 = False
    elif p["态"] != "运行":
        核对位 = "不核"
        原因.append(f"态={p['态']}，非运行不过继")
        灯 = False
    elif p["父进程号"] != 哨兵号:
        核对位 = "不过" if 证 is not None else "未过继"
        原因.append("父号未钉哨兵")
        if 证 is not None:
            原因.append("证据与父号漂移")
        灯 = False
    else:
        灯 = _哨兵灯(p, 证, 哨可核)
        if 灯:
            核对位 = "通过"
        else:
            核对位 = "不过"
            if 证 is None:
                原因.append("无证钉父")
            elif 证["证据态"] != "在证":
                原因.append("过继证据已抹")
            elif not _证可核(证):
                原因.append("过继证据不可核")
            elif 证["新父号"] != 哨兵号:
                原因.append("证据新父非哨兵")
            if not 哨可核:
                原因.append("哨兵展示名被别名冒充")
    return {
        "子进程号": 子进程号,
        "父进程号": p["父进程号"],
        "过继证据": (
            None
            if 证 is None
            else {
                "证号": 证["证号"],
                "算法": 证["算法"],
                "哈希": 证["哈希"],
                "证据态": 证["证据态"],
                "可核": _证可核(证),
                "新父号": 证["新父号"],
            }
        ),
        "世代摘要": _世代摘要(证),
        "核对位": 核对位,
        "原因": 原因,
        "哨兵灯": "亮" if 灯 else "灭",
        "旧父时间线": (证["旧父线"] if 证 is not None else "—"),
        "算法": 过继算法,
    }


def 读父(c: sqlite3.Connection, 子进程号: str) -> dict:
    """读父口：过继同笔臂 —— 证据缺失/已抹/不可核一律整拒，父号禁漂回旧父。"""
    p = c.execute("SELECT * FROM 进程树 WHERE 进程号=?", (子进程号,)).fetchone()
    if p is None:
        raise 收尸异常("进程不在树")
    if 子进程号 == 哨兵号:
        return {
            "子进程号": 子进程号,
            "父进程号": p["父进程号"],
            "过继证据": None,
            "世代摘要": "哨兵本尊",
            "核对位": "不核",
            "哨兵灯": "灭",
            "算法": 过继算法,
        }
    if p["态"] != "运行":
        return {
            "子进程号": 子进程号,
            "父进程号": p["父进程号"],
            "过继证据": None,
            "世代摘要": "不核",
            "核对位": "不核",
            "哨兵灯": "灭",
            "算法": 过继算法,
        }
    if p["父进程号"] == 哨兵号:
        证 = _证行(c, 子进程号)
        if 证 is None:
            raise 收尸异常(
                "读父整拒：哨兵钉父缺过继证据",
                详情={"父进程号": p["父进程号"], "哨兵灯": "灭", "证号": None, "证据态": "无证"},
            )
        if 证["证据态"] != "在证":
            raise 收尸异常(
                "读父整拒：过继证据已抹，父号禁漂回旧父",
                详情={
                    "父进程号": p["父进程号"],
                    "哨兵灯": "灭",
                    "证号": 证["证号"],
                    "证据态": 证["证据态"],
                },
            )
        if not _证可核(证):
            raise 收尸异常(
                "读父整拒：过继证据不可核",
                详情={"父进程号": p["父进程号"], "哨兵灯": "灭", "证号": 证["证号"]},
            )
        if not _哨兵名可核(c):
            raise 收尸异常(
                "读父整拒：哨兵展示名被别名冒充",
                详情={"父进程号": p["父进程号"], "哨兵灯": "灭", "证号": 证["证号"]},
            )
        return 核证(c, 子进程号)
    证 = _证行(c, 子进程号)
    if 证 is not None and 证["证据态"] == "在证":
        raise 收尸异常(
            "读父整拒：父号已漂移，证据在册",
            详情={"父进程号": p["父进程号"], "哨兵灯": "灭", "证号": 证["证号"]},
        )
    return 核证(c, 子进程号)


def 过继视图(c: sqlite3.Connection) -> dict:
    """过继页五列（新父/旧父时间线/世代摘要/证据态/哨兵灯）与核证同源同次刷新。"""
    刷新时 = 现在()
    哨名 = _哨兵名(c)
    哨可核 = 哨名 == 哨兵展示名
    行 = []
    for r in c.execute("SELECT * FROM 进程树 ORDER BY 进程号"):
        p = dict(r)
        if p["进程号"] == 哨兵号:
            continue
        证 = _证行(c, p["进程号"])
        if p["父进程号"] != 哨兵号 and 证 is None:
            continue
        灯 = _哨兵灯(p, 证, 哨可核)
        核 = 核证(c, p["进程号"])
        行.append(
            {
                "子进程号": p["进程号"],
                "名": p["名"],
                "新父": p["父进程号"],
                "旧父时间线": (证["旧父线"] if 证 is not None else "—"),
                "世代摘要": _世代摘要(证),
                "证据态": _证据态(p, 证, 哨可核),
                "哨兵灯": "亮" if 灯 else "灭",
                "证号": (证["证号"] if 证 is not None else None),
                "核证": 核,
            }
        )
    return {
        "刷新时": 刷新时,
        "算法": 过继算法,
        "哨兵号": 哨兵号,
        "哨兵展示名": 哨名,
        "哨兵名可核": 哨可核,
        "行": 行,
    }


def 进程树行(c: sqlite3.Connection) -> list[dict]:
    """进程树父号列与核证父号同一次读取、同跳变。"""
    哨可核 = _哨兵名可核(c)
    全部 = [dict(r) for r in c.execute("SELECT * FROM 进程树 ORDER BY 入树时, 进程号")]
    for d in 全部:
        if d["进程号"] == 哨兵号:
            d["核证父号"] = d["父进程号"]
            d["哨兵灯"] = "灭"
            continue
        证 = _证行(c, d["进程号"])
        灯 = _哨兵灯(d, 证, 哨可核)
        d["哨兵灯"] = "亮" if 灯 else "灭"
        if d["父进程号"] == 哨兵号 and d["态"] == "运行":
            d["核证父号"] = 哨兵号 if 灯 else None
        else:
            d["核证父号"] = d["父进程号"]
    return 全部


def 退出账带回跳(c: sqlite3.Connection) -> list[dict]:
    """退出账行可回跳过继证据；仅作回跳，不充当唯一钉父真相。"""
    rows = [dict(r) for r in c.execute("SELECT * FROM 退出账 ORDER BY 退出时 DESC")]
    for r in rows:
        回跳 = [
            {
                "证号": x["证号"],
                "子进程号": x["子进程号"],
                "新父号": x["新父号"],
                "证据态": x["证据态"],
            }
            for x in c.execute(
                "SELECT 证号,子进程号,新父号,证据态 FROM 过继证 "
                "WHERE 旧父号=? OR 旧父线 LIKE ? ORDER BY 落证时",
                (r["进程号"], f"%{r['进程号']}%"),
            )
        ]
        r["过继回跳"] = 回跳
    return rows


def _差异键(c: sqlite3.Connection) -> list[dict]:
    """错码/错父/无证等静默归入收尸验差异键，每条带证号以便点回过继证据。"""
    差异: list[dict] = []
    哨可核 = _哨兵名可核(c)
    procs = {r["进程号"]: dict(r) for r in c.execute("SELECT * FROM 进程树")}

    for r in c.execute("SELECT 子进程号, COUNT(*) n FROM 过继证 GROUP BY 子进程号 HAVING n > 1"):
        差异.append(
            {"键": "双父", "子进程号": r["子进程号"], "父进程号": None, "证号": None, "说明": "同子多证"}
        )

    for pid, p in procs.items():
        if pid == 哨兵号:
            continue
        父号 = p["父进程号"]
        证 = _证行(c, pid)
        证号 = 证["证号"] if 证 is not None else None
        父 = procs.get(父号) if 父号 else None
        if 父号 and 父 is None:
            差异.append(
                {"键": "错父", "子进程号": pid, "父进程号": 父号, "证号": 证号, "说明": "父不在树"}
            )
        elif 父 is not None and 父["态"] in ("僵尸", "已收") and p["态"] != "已收":
            差异.append(
                {
                    "键": "错父",
                    "子进程号": pid,
                    "父进程号": 父号,
                    "证号": 证号,
                    "说明": f"父态={父['态']}，子未过继",
                }
            )
        if p["态"] != "运行":
            continue
        if 父号 == 哨兵号:
            if 证 is None:
                差异.append(
                    {"键": "无证钉父", "子进程号": pid, "父进程号": 父号, "证号": None, "说明": "哨兵钉父无证"}
                )
            else:
                if 证["证据态"] != "在证":
                    差异.append(
                        {
                            "键": "证据已抹",
                            "子进程号": pid,
                            "父进程号": 父号,
                            "证号": 证号,
                            "说明": "证据态=已抹",
                        }
                    )
                elif not _证可核(证):
                    差异.append(
                        {
                            "键": "证据不可核",
                            "子进程号": pid,
                            "父进程号": 父号,
                            "证号": 证号,
                            "说明": "哈希/算法不符",
                        }
                    )
                elif not 哨可核:
                    差异.append(
                        {
                            "键": "别名冒充",
                            "子进程号": pid,
                            "父进程号": 父号,
                            "证号": 证号,
                            "说明": "哨兵展示名非『哨兵』",
                        }
                    )
                if 证["新父号"] != 哨兵号:
                    差异.append(
                        {
                            "键": "父号漂移",
                            "子进程号": pid,
                            "父进程号": 父号,
                            "证号": 证号,
                            "说明": "证据新父非哨兵",
                        }
                    )
        elif 证 is not None and 证["证据态"] == "在证":
            差异.append(
                {
                    "键": "父号漂移",
                    "子进程号": pid,
                    "父进程号": 父号,
                    "证号": 证号,
                    "说明": "证据在册但父号未钉哨兵",
                }
            )

    for r in c.execute("SELECT * FROM 过继证"):
        if r["子进程号"] not in procs:
            差异.append(
                {
                    "键": "证据无主",
                    "子进程号": r["子进程号"],
                    "父进程号": None,
                    "证号": r["证号"],
                    "说明": "证据所指子进程不在树",
                }
            )

    for r in c.execute("SELECT * FROM 退出账"):
        if r["退出码"] < 0 or r["退出码"] > 255:
            差异.append(
                {
                    "键": "错码",
                    "子进程号": r["进程号"],
                    "父进程号": None,
                    "证号": None,
                    "说明": f"退出码={r['退出码']}",
                }
            )
    return 差异


def 校验收尸(c: sqlite3.Connection, 进程号: str | None = None) -> dict:
    僵尸 = [
        dict(r)
        for r in c.execute("SELECT * FROM 进程树 WHERE 态='僵尸' ORDER BY 进程号").fetchall()
    ]
    待收 = [
        dict(r)
        for r in c.execute("SELECT * FROM 收割队列 WHERE 状态='待收' ORDER BY 编号").fetchall()
    ]
    幽灵 = []
    for z in 僵尸:
        hit = any(q["僵尸进程号"] == z["进程号"] for q in 待收)
        if not hit:
            幽灵.append(z["进程号"])
    多队 = []
    for q in 待收:
        p = c.execute("SELECT 态 FROM 进程树 WHERE 进程号=?", (q["僵尸进程号"],)).fetchone()
        if p is None or p["态"] != "僵尸":
            多队.append(q["僵尸进程号"])
    差异键 = _差异键(c)
    valid = len(幽灵) == 0 and len(多队) == 0
    out = {
        "valid": valid,
        "口径": 口径名,
        "僵尸数": len(僵尸),
        "待收数": len(待收),
        "幽灵僵尸无队": 幽灵,
        "队列无对应僵尸": 多队,
        "差异键": 差异键,
        "过继valid": len(差异键) == 0,
    }
    if 进程号:
        out["焦点"] = dict(
            c.execute("SELECT * FROM 进程树 WHERE 进程号=?", (进程号,)).fetchone() or {}
        )
        try:
            out["核证"] = 核证(c, 进程号)
        except 收尸异常 as e:
            out["核证"] = {"错误": str(e), **e.详情}
    return out


def 总览(c: sqlite3.Connection) -> dict:
    return {
        "进程": c.execute("SELECT COUNT(*) n FROM 进程树").fetchone()["n"],
        "运行": c.execute("SELECT COUNT(*) n FROM 进程树 WHERE 态='运行'").fetchone()["n"],
        "僵尸": c.execute("SELECT COUNT(*) n FROM 进程树 WHERE 态='僵尸'").fetchone()["n"],
        "已收": c.execute("SELECT COUNT(*) n FROM 进程树 WHERE 态='已收'").fetchone()["n"],
        "信号在途": c.execute("SELECT COUNT(*) n FROM 信号廊 WHERE 状态='已投递'").fetchone()["n"],
        "待收队列": c.execute("SELECT COUNT(*) n FROM 收割队列 WHERE 状态='待收'").fetchone()["n"],
        "过继证": c.execute("SELECT COUNT(*) n FROM 过继证").fetchone()["n"],
        "空桩": c.execute("SELECT COUNT(*) n FROM 空桩").fetchone()["n"],
    }


def 演示复位(c: sqlite3.Connection) -> dict:
    from app.seed import STUBS, 建表

    c.executescript(建表)
    初始化(c)
    if c.in_transaction:
        c.commit()
    for t in ("收尸账", "收割队列", "退出账", "信号廊", "过继证"):
        c.execute(f"DELETE FROM {t}")
    c.execute("DELETE FROM 进程树 WHERE 进程号 != '1'")
    c.execute(
        "UPDATE 进程树 SET 名=?, 态='运行', 父进程号='', 信号掩码='', 更新时=? WHERE 进程号='1'",
        (哨兵展示名, 现在()),
    )
    for 名 in STUBS:
        c.execute("INSERT OR IGNORE INTO 空桩(名,状态) VALUES(?, '空桩')", (名,))
    c.commit()
    return {"ok": True}
