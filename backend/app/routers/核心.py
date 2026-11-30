from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.db import 连接
from app.modules import 进程信号收尸
from app.seed import 现在

api = APIRouter()


def 行(r):
    return dict(r) if r is not None else None


def 冲突(e: 进程信号收尸.收尸异常) -> HTTPException:
    return HTTPException(409, detail={"错误": str(e), **e.详情})


@api.get("/健康")
def 健康():
    return {"ok": True, "服务": "收尸湾"}


@api.get("/总览")
def 总览():
    c = 连接()
    try:
        return 进程信号收尸.总览(c)
    finally:
        c.close()


@api.get("/空桩")
def 空桩列表():
    c = 连接()
    rows = [行(r) for r in c.execute("SELECT * FROM 空桩 ORDER BY 名").fetchall()]
    c.close()
    return rows


@api.get("/进程树")
def 列进程():
    c = 连接()
    try:
        return 进程信号收尸.进程树行(c)
    finally:
        c.close()


class 进程入(BaseModel):
    进程号: str
    名: str
    父进程号: str = "1"


@api.post("/进程树")
def 写进程(body: 进程入):
    c = 连接()
    try:
        return 进程信号收尸.登记进程(c, body.进程号, body.名, body.父进程号)
    except 进程信号收尸.收尸异常 as e:
        raise 冲突(e) from e
    finally:
        c.close()


@api.get("/信号廊")
def 列信号():
    c = 连接()
    rows = [行(r) for r in c.execute("SELECT * FROM 信号廊 ORDER BY 投递时 DESC").fetchall()]
    c.close()
    return rows


class 信号入(BaseModel):
    目标进程号: str
    信号名: str = "SIGTERM"


@api.post("/信号廊/投递")
def 投递(body: 信号入):
    c = 连接()
    try:
        return 进程信号收尸.投递信号(c, body.目标进程号, body.信号名)
    except 进程信号收尸.收尸异常 as e:
        raise 冲突(e) from e
    finally:
        c.close()


class 掩码入(BaseModel):
    进程号: str
    信号掩码: str = ""


@api.post("/进程树/掩码")
def 设掩码(body: 掩码入):
    c = 连接()
    p = c.execute("SELECT 1 FROM 进程树 WHERE 进程号=?", (body.进程号,)).fetchone()
    if not p:
        c.close()
        raise HTTPException(404, "进程不存在")
    c.execute(
        "UPDATE 进程树 SET 信号掩码=?, 更新时=? WHERE 进程号=?",
        (body.信号掩码, 现在(), body.进程号),
    )
    c.commit()
    c.close()
    return {"ok": True, "进程号": body.进程号, "信号掩码": body.信号掩码}


@api.get("/退出账")
def 列退出():
    c = 连接()
    try:
        return 进程信号收尸.退出账带回跳(c)
    finally:
        c.close()


class 退出入(BaseModel):
    进程号: str
    退出码: int = 0


@api.post("/退出账/标记")
def 标记退出(body: 退出入):
    c = 连接()
    try:
        return 进程信号收尸.标记退出(c, body.进程号, body.退出码)
    except 进程信号收尸.收尸异常 as e:
        raise 冲突(e) from e
    finally:
        c.close()


@api.get("/收尸账")
def 列收尸():
    c = 连接()
    rows = [行(r) for r in c.execute("SELECT * FROM 收尸账 ORDER BY 收割时 DESC").fetchall()]
    c.close()
    return rows


@api.get("/收割队列")
def 列队列():
    c = 连接()
    rows = [行(r) for r in c.execute("SELECT * FROM 收割队列 ORDER BY 编号").fetchall()]
    c.close()
    return rows


class 收割入(BaseModel):
    僵尸进程号: str
    收割方: str | None = None


@api.post("/收尸账/收割")
def 收割(body: 收割入):
    c = 连接()
    try:
        return 进程信号收尸.收割僵尸(c, body.僵尸进程号, body.收割方)
    except 进程信号收尸.收尸异常 as e:
        raise 冲突(e) from e
    finally:
        c.close()


@api.get("/收尸验")
def 收尸验(进程号: str | None = None):
    c = 连接()
    try:
        return 进程信号收尸.校验收尸(c, 进程号)
    finally:
        c.close()


# ---------------------------------------------------------------- 过继接口


@api.get("/过继视图")
def 过继视图():
    c = 连接()
    try:
        return 进程信号收尸.过继视图(c)
    finally:
        c.close()


@api.get("/过继核证")
def 过继核证(子进程号: str):
    c = 连接()
    try:
        return 进程信号收尸.核证(c, 子进程号)
    except 进程信号收尸.收尸异常 as e:
        raise 冲突(e) from e
    finally:
        c.close()


@api.get("/读父")
def 读父(子进程号: str):
    """过继同笔臂：证据缺失/已抹/不可核 → 409 整拒；父号仍钉哨兵。"""
    c = 连接()
    try:
        return 进程信号收尸.读父(c, 子进程号)
    except 进程信号收尸.收尸异常 as e:
        raise 冲突(e) from e
    finally:
        c.close()


class 改挂入(BaseModel):
    子进程号: str
    期望旧父: str | None = None


@api.post("/过继/改挂")
def 改挂(body: 改挂入):
    c = 连接()
    try:
        return 进程信号收尸.改挂过继(c, body.子进程号, body.期望旧父)
    except 进程信号收尸.收尸异常 as e:
        raise 冲突(e) from e
    finally:
        c.close()


class 抹证入(BaseModel):
    子进程号: str | None = None
    证号: str | None = None


@api.post("/过继/抹证")
def 抹证(body: 抹证入):
    c = 连接()
    try:
        return 进程信号收尸.抹证(c, body.子进程号, body.证号)
    except 进程信号收尸.收尸异常 as e:
        raise 冲突(e) from e
    finally:
        c.close()


# ---------------------------------------------------------------- 演示


@api.post("/演示/复位")
def 演示复位():
    c = 连接()
    try:
        return 进程信号收尸.演示复位(c)
    finally:
        c.close()


@api.post("/演示/父子退出")
def 演示父子():
    c = 连接()
    try:
        进程信号收尸.演示复位(c)
        进程信号收尸.登记进程(c, "100", "父甲", "1")
        进程信号收尸.登记进程(c, "101", "子乙", "100")
        进程信号收尸.投递信号(c, "100", "SIGTERM")
        ex = 进程信号收尸.标记退出(c, "100", 15)
        child = 行(c.execute("SELECT * FROM 进程树 WHERE 进程号='101'").fetchone())
        return {
            "退出": ex,
            "子进程": child,
            "核证": 进程信号收尸.核证(c, "101"),
            "视图": 进程信号收尸.过继视图(c),
            "校验": 进程信号收尸.校验收尸(c),
        }
    except 进程信号收尸.收尸异常 as e:
        raise 冲突(e) from e
    finally:
        c.close()


@api.post("/演示/双子过继")
def 演示双子():
    """父甲 300 下双子 301/302，同退各自过继、互不串世代。"""
    c = 连接()
    try:
        进程信号收尸.演示复位(c)
        进程信号收尸.登记进程(c, "300", "父甲", "1")
        进程信号收尸.登记进程(c, "301", "子丙", "300")
        进程信号收尸.登记进程(c, "302", "子丁", "300")
        ex = 进程信号收尸.标记退出(c, "300", 0)
        return {
            "退出": ex,
            "核证301": 进程信号收尸.核证(c, "301"),
            "核证302": 进程信号收尸.核证(c, "302"),
            "视图": 进程信号收尸.过继视图(c),
            "校验": 进程信号收尸.校验收尸(c),
        }
    except 进程信号收尸.收尸异常 as e:
        raise 冲突(e) from e
    finally:
        c.close()


@api.post("/演示/半截过继")
def 演示半截():
    """半截掐断：父号已改、证据未落即抛错；整笔回滚，树上仍挂旧父。"""
    c = 连接()
    try:
        进程信号收尸.演示复位(c)
        进程信号收尸.登记进程(c, "400", "父甲", "1")
        进程信号收尸.登记进程(c, "401", "子乙", "400")
        进程信号收尸.半截注入点 = "过继更新后"
        try:
            try:
                进程信号收尸.标记退出(c, "400", 0)
                掐断 = {"已抛错": False}
            except 进程信号收尸.收尸异常 as e:
                掐断 = {"已抛错": True, "错误": str(e)}
        finally:
            进程信号收尸.半截注入点 = None
        child = c.execute("SELECT 父进程号,态 FROM 进程树 WHERE 进程号='401'").fetchone()
        return {
            "掐断": 掐断,
            "子乙父号": child["父进程号"] if child else None,
            "子乙态": child["态"] if child else None,
            "回滚到旧父": bool(child and child["父进程号"] == "400"),
            "子乙证数": c.execute("SELECT COUNT(*) n FROM 过继证 WHERE 子进程号='401'").fetchone()["n"],
            "校验": 进程信号收尸.校验收尸(c),
        }
    finally:
        c.close()


@api.post("/演示/收割")
def 演示收割():
    c = 连接()
    try:
        z = c.execute("SELECT 进程号 FROM 进程树 WHERE 态='僵尸' ORDER BY 进程号 LIMIT 1").fetchone()
        if not z:
            进程信号收尸.演示复位(c)
            进程信号收尸.登记进程(c, "200", "待收演示", "1")
            进程信号收尸.标记退出(c, "200", 0)
            zpid = "200"
        else:
            zpid = z["进程号"]
        return 进程信号收尸.收割僵尸(c, zpid)
    except 进程信号收尸.收尸异常 as e:
        raise 冲突(e) from e
    finally:
        c.close()
