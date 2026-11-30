"""收尸湾 · 孤儿过继到哨兵（17-reparent-to-init）钉父验收。

五册夹具（与 fixtures/过继夹具/*.json 对应）：
- 过继同笔夹：父退单子过继，新父恒哨兵且证据可核；
- 读父缺口夹：抹证后再读父按「过继同笔臂」整拒，父号禁漂回旧父；
- 哨兵改挂拒册：哨兵行禁止被改挂；别名冒充整拒；
- 双子同退过继册：双子各自过继、互不串世代、邻子隔离；
- 半截掐断回滚册：半截抛错整笔回滚，树上仍挂旧父。

另含：同子并发改挂只许一笔成功（真被拒者须是文件锁/父号前置失败，而非同线程连点）。
"""

import json
import os
import tempfile
import threading
import unittest
from pathlib import Path

os.environ["数据目录"] = tempfile.mkdtemp(prefix="reapbay-test-")

from app import seed  # noqa: E402
from app.db import 连接  # noqa: E402
from app.modules import 进程信号收尸 as 收尸  # noqa: E402

夹具目录 = Path(__file__).resolve().parent.parent.parent / "fixtures" / "过继夹具"


def 取路径(d, 路径):
    cur = d
    for k in 路径:
        cur = cur[k]
    return cur


class 底座(unittest.TestCase):
    def setUp(self):
        seed.初始化库()
        c = 连接()
        收尸.演示复位(c)
        c.close()
        收尸.半截注入点 = None

    def tearDown(self):
        收尸.半截注入点 = None

    def 连(self):
        return 连接()


# ---------------------------------------------------------------- 一、过继同笔夹


class 过继同笔夹(底座):
    def test_父退单子过继_新父恒哨兵且证据可核(self):
        c = self.连()
        收尸.登记进程(c, "100", "父甲", "1")
        收尸.登记进程(c, "101", "子乙", "100")
        收尸.投递信号(c, "100", "SIGTERM")
        ex = 收尸.标记退出(c, "100", 15)
        self.assertEqual(ex["过继数"], 1)
        self.assertEqual(len(ex["过继证"]), 1)

        核 = 收尸.核证(c, "101")
        self.assertEqual(核["父进程号"], "1")
        self.assertEqual(核["核对位"], "通过")
        self.assertEqual(核["哨兵灯"], "亮")
        self.assertEqual(核["世代摘要"], "第1代｜100")
        self.assertEqual(核["过继证据"]["证据态"], "在证")
        self.assertEqual(核["过继证据"]["算法"], "sha256")
        self.assertTrue(核["过继证据"]["可核"])
        self.assertEqual(核["过继证据"]["哈希"], 收尸.过继哈希("100", "101"))

        # 证据行与核证同源
        证 = c.execute("SELECT * FROM 过继证 WHERE 子进程号='101'").fetchone()
        self.assertEqual(证["算法"], "sha256")
        self.assertEqual(证["证据态"], "在证")
        self.assertEqual(证["旧父线"], "100")

        # 过继页五列与核证同一次刷新同源
        视图 = 收尸.过继视图(c)
        row = next(r for r in 视图["行"] if r["子进程号"] == "101")
        self.assertEqual(row["新父"], "1")
        self.assertEqual(row["旧父时间线"], "100")
        self.assertEqual(row["世代摘要"], "第1代｜100")
        self.assertEqual(row["证据态"], "在证")
        self.assertEqual(row["哨兵灯"], "亮")
        self.assertEqual(row["核证"], 核)

        # 读父可达且证齐
        读 = 收尸.读父(c, "101")
        self.assertEqual(读["父进程号"], "1")
        self.assertEqual(读["核对位"], "通过")

        # 进程树父号列与核证同跳变
        树 = {r["进程号"]: r for r in 收尸.进程树行(c)}
        self.assertEqual(树["101"]["父进程号"], "1")
        self.assertEqual(树["101"]["核证父号"], "1")
        self.assertEqual(树["101"]["哨兵灯"], "亮")

        self.assertEqual(收尸.校验收尸(c)["差异键"], [])
        c.close()

    def test_夹具册可加载(self):
        册 = json.loads((夹具目录 / "过继同笔夹.json").read_text(encoding="utf-8"))
        self.assertEqual(册["臂"], "过继同笔臂")
        self.assertGreaterEqual(len(册["断言"]), 10)


# ---------------------------------------------------------------- 二、读父缺口夹


class 读父缺口夹(底座):
    def test_抹证后读父整拒_父号与灯分列(self):
        c = self.连()
        收尸.登记进程(c, "110", "父甲", "1")
        收尸.登记进程(c, "111", "子乙", "110")
        收尸.标记退出(c, "110", 0)
        self.assertEqual(收尸.核证(c, "111")["核对位"], "通过")

        抹 = 收尸.抹证(c, "111")
        self.assertEqual(抹["证据态"], "已抹")
        self.assertEqual(抹["父进程号"], "1")  # 抹证不动父号

        # 读父整拒（同笔臂）
        with self.assertRaises(收尸.收尸异常) as cm:
            收尸.读父(c, "111")
        self.assertIn("已抹", str(cm.exception))
        self.assertEqual(cm.exception.详情["父进程号"], "1")
        self.assertEqual(cm.exception.详情["哨兵灯"], "灭")

        # 父号与灯分列验：父号仍哨兵（禁漂回 111 的旧父 110），灯灭
        row = c.execute("SELECT 父进程号 FROM 进程树 WHERE 进程号='111'").fetchone()
        self.assertEqual(row["父进程号"], "1")
        树 = {r["进程号"]: r for r in 收尸.进程树行(c)}
        self.assertEqual(树["111"]["父进程号"], "1")
        self.assertEqual(树["111"]["哨兵灯"], "灭")
        self.assertIsNone(树["111"]["核证父号"])

        核 = 收尸.核证(c, "111")
        self.assertEqual(核["哨兵灯"], "灭")
        self.assertEqual(核["核对位"], "不过")
        self.assertEqual(核["过继证据"]["证据态"], "已抹")

        视图 = 收尸.过继视图(c)
        row = next(r for r in 视图["行"] if r["子进程号"] == "111")
        self.assertEqual(row["新父"], "1")
        self.assertEqual(row["证据态"], "已抹")
        self.assertEqual(row["哨兵灯"], "灭")

        # 改挂失败闭（已在哨兵）
        with self.assertRaises(收尸.收尸异常):
            收尸.改挂过继(c, "111")

        # 差异键归入证据已抹，且能点回证号
        差异 = 收尸.校验收尸(c)["差异键"]
        抹键 = [d for d in 差异 if d["键"] == "证据已抹" and d["子进程号"] == "111"]
        self.assertEqual(len(抹键), 1)
        self.assertIsNotNone(抹键[0]["证号"])
        self.assertEqual(收尸.校验收尸(c)["过继valid"], False)
        c.close()


# ---------------------------------------------------------------- 三、哨兵改挂拒册


class 哨兵改挂拒册(底座):
    def test_哨兵行禁改挂(self):
        c = self.连()
        with self.assertRaises(收尸.收尸异常) as cm:
            收尸.改挂过继(c, "1")
        self.assertIn("哨兵行禁止被改挂", str(cm.exception))
        with self.assertRaises(收尸.收尸异常):
            收尸.过继孤儿(c, "1")
        self.assertEqual(收尸.核证(c, "1")["核对位"], "不核")
        self.assertEqual(收尸.核证(c, "1")["哨兵灯"], "灭")
        c.close()

    def test_别名冒充整拒(self):
        c = self.连()
        c.execute("UPDATE 进程树 SET 名='init骗' WHERE 进程号='1'")
        c.commit()
        self.assertFalse(收尸.过继视图(c)["哨兵名可核"])
        收尸.登记进程(c, "120", "父甲", "1")
        收尸.登记进程(c, "121", "子乙", "120")
        # 父退出连带过继：哨兵名不可核 → 整笔失败闭
        with self.assertRaises(收尸.收尸异常):
            收尸.标记退出(c, "120", 0)
        p = c.execute("SELECT 态 FROM 进程树 WHERE 进程号='120'").fetchone()
        self.assertEqual(p["态"], "运行")  # 退出整笔回滚
        k = c.execute("SELECT 父进程号 FROM 进程树 WHERE 进程号='121'").fetchone()
        self.assertEqual(k["父进程号"], "120")  # 子仍挂原父
        # 别名冒充：父退出整笔回滚，121 未落任何过继证
        self.assertEqual(c.execute("SELECT COUNT(*) n FROM 过继证 WHERE 子进程号='121'").fetchone()["n"], 0)
        c.close()


# ---------------------------------------------------------------- 四、双子同退过继册


class 双子同退过继册(底座):
    def test_双子各自过继互不串世代(self):
        c = self.连()
        收尸.登记进程(c, "130", "父甲", "1")
        收尸.登记进程(c, "131", "子丙", "130")
        收尸.登记进程(c, "132", "子丁", "130")
        ex = 收尸.标记退出(c, "130", 0)
        self.assertEqual(ex["过继数"], 2)

        a = 收尸.核证(c, "131")
        b = 收尸.核证(c, "132")
        for r in (a, b):
            self.assertEqual(r["父进程号"], "1")
            self.assertEqual(r["世代摘要"], "第1代｜130")
            self.assertEqual(r["核对位"], "通过")
        self.assertNotEqual(a["过继证据"]["证号"], b["过继证据"]["证号"])

        # 邻子隔离：抹子丙的证，子丁证据与父号不动
        丁前 = 收尸.核证(c, "132")
        收尸.抹证(c, "131")
        self.assertEqual(收尸.核证(c, "131")["哨兵灯"], "灭")
        丁后 = 收尸.核证(c, "132")
        self.assertEqual(丁后["父进程号"], "1")
        self.assertEqual(丁后["哨兵灯"], "亮")
        self.assertEqual(丁后["过继证据"]["证号"], 丁前["过继证据"]["证号"])
        self.assertEqual(
            c.execute("SELECT 父进程号 FROM 进程树 WHERE 进程号='132'").fetchone()["父进程号"], "1"
        )
        c.close()


# ---------------------------------------------------------------- 五、半截掐断回滚册


class 半截掐断回滚册(底座):
    def test_半截掐断整笔回滚旧父(self):
        c = self.连()
        收尸.登记进程(c, "140", "父甲", "1")
        收尸.登记进程(c, "141", "子乙", "140")
        收尸.半截注入点 = "过继更新后"
        try:
            with self.assertRaises(收尸.收尸异常):
                收尸.标记退出(c, "140", 0)
        finally:
            收尸.半截注入点 = None

        k = c.execute("SELECT 父进程号,态 FROM 进程树 WHERE 进程号='141'").fetchone()
        self.assertEqual(k["父进程号"], "140")  # 树上仍挂旧父
        self.assertEqual(k["态"], "运行")
        p = c.execute("SELECT 态 FROM 进程树 WHERE 进程号='140'").fetchone()
        self.assertEqual(p["态"], "运行")  # 父退出整笔回滚
        # 半截回滚：141 未落任何过继证
        self.assertEqual(c.execute("SELECT COUNT(*) n FROM 过继证 WHERE 子进程号='141'").fetchone()["n"], 0)
        self.assertEqual(c.execute("SELECT COUNT(*) n FROM 退出账").fetchone()["n"], 0)
        self.assertEqual(c.execute("SELECT COUNT(*) n FROM 收割队列").fetchone()["n"], 0)
        c.close()

    def test_半截后重试成功(self):
        c = self.连()
        收尸.登记进程(c, "150", "父甲", "1")
        收尸.登记进程(c, "151", "子乙", "150")
        收尸.半截注入点 = "过继更新后"
        try:
            with self.assertRaises(收尸.收尸异常):
                收尸.标记退出(c, "150", 0)
        finally:
            收尸.半截注入点 = None
        收尸.标记退出(c, "150", 0)  # 掐断解除后重试整笔成功
        self.assertEqual(收尸.核证(c, "151")["核对位"], "通过")
        self.assertEqual(c.execute("SELECT COUNT(*) n FROM 过继证 WHERE 子进程号='151'").fetchone()["n"], 1)
        c.close()


# ---------------------------------------------------------------- 并发改挂（真并发）


class 同子并发改挂(底座):
    def test_并发改挂只许一笔成功(self):
        c = self.连()
        收尸.登记进程(c, "160", "父甲", "1")
        收尸.登记进程(c, "161", "子乙", "160")
        收尸.演示复位(c) if False else None
        # 保持 160/161 但不退出父，使 161 仍挂 160，可被改挂
        c.close()

        结果 = []
        屏障 = threading.Barrier(2)

        def 一笔():
            cc = 连接()
            try:
                屏障.wait(timeout=5)
                r = 收尸.改挂过继(cc, "161")
                结果.append(("成", r["证号"]))
            except Exception as e:  # noqa: BLE001
                结果.append(("败", type(e).__name__, str(e)))
            finally:
                cc.close()

        ts = [threading.Thread(target=一笔) for _ in range(2)]
        for t in ts:
            t.start()
        for t in ts:
            t.join(timeout=10)

        成 = [r for r in 结果 if r[0] == "成"]
        败 = [r for r in 结果 if r[0] == "败"]
        self.assertEqual(len(成), 1, f"应恰好一笔成功，实得 {结果}")
        self.assertEqual(len(败), 1, f"另一笔必须失败闭，实得 {结果}")

        cc = 连接()
        证 = cc.execute("SELECT COUNT(*) n FROM 过继证 WHERE 子进程号='161'").fetchone()["n"]
        self.assertEqual(证, 1, "只留单侧证据")
        self.assertEqual(收尸.核证(cc, "161")["核对位"], "通过")
        cc.close()


# ---------------------------------------------------------------- 收尸验差异键回跳


class 收尸验回跳(底座):
    def test_退出账可回跳过继证据(self):
        c = self.连()
        收尸.登记进程(c, "170", "父甲", "1")
        收尸.登记进程(c, "171", "子乙", "170")
        收尸.标记退出(c, "170", 0)
        账 = 收尸.退出账带回跳(c)
        row = next(r for r in 账 if r["进程号"] == "170")
        self.assertEqual(len(row["过继回跳"]), 1)
        self.assertEqual(row["过继回跳"][0]["子进程号"], "171")
        self.assertEqual(row["过继回跳"][0]["证据态"], "在证")
        c.close()

    def test_错父静默进差异键(self):
        c = self.连()
        收尸.登记进程(c, "180", "父甲", "1")
        收尸.登记进程(c, "181", "子乙", "180")
        # 直接把父切成僵尸态绕过过继，制造错父/无证钉父
        c.execute("UPDATE 进程树 SET 态='僵尸' WHERE 进程号='180'")
        c.execute("UPDATE 进程树 SET 父进程号='180' WHERE 进程号='181'")
        c.commit()
        差异 = 收尸.校验收尸(c)["差异键"]
        self.assertTrue(any(d["键"] == "错父" and d["子进程号"] == "181" for d in 差异))
        c.close()


if __name__ == "__main__":
    unittest.main()
