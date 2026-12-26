import unittest,tempfile,concurrent.futures
from team import *
class Team(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.p=Path(t.name)
        self.c=connect(self.p)
        self.addCleanup(self.c.close)
        change(self.c,'lead','建单','task-a','<script>','来源','检查','worker,host_a','-','资料核对')
    def test_race(self):
        def race(i):
            c=connect(self.p)
            try:
                try:change(c,['worker','host_a'][i%2],'认领','task-a','1','开始')
                except ValueError:return 0
                return 1
            finally:c.close()
        with concurrent.futures.ThreadPoolExecutor(6) as pool:
            self.assertEqual(sum(pool.map(race,range(12))),1)
        self.assertEqual(self.c.execute('select count(*) from events').fetchone()[0],2)
    def test_lifecycle(self):
        c=self.c
        change(c,'lead','建单','task-b','依赖','原始','证据','lead','task-a','主审统筹')
        with self.assertRaises(ValueError):change(c,'lead','认领','task-b','1','未解锁')
        change(c,'worker','认领','task-a','1','开始')
        with self.assertRaises(ValueError):change(c,'host_a','提交','task-a','2','越权')
        change(c,'worker','交回','task-a','2','需要换人')
        change(c,'host_a','认领','task-a','3','接手')
        change(c,'host_a','提交','task-a','4','证据1')
        with self.assertRaises(ValueError):change(c,'host_a','通过','task-a','5','自验')
        change(c,'lead','退修','task-a','5','缺项')
        change(c,'host_a','提交','task-a','6','证据2')
        change(c,'lead','通过','task-a','7','完整')
        change(c,'lead','认领','task-b','1','已解锁')
        render(c,self.p)
        self.assertNotIn('<script>',(self.p/'看板.html').read_text('utf8'))
    def test_zones(self):
        c=self.c
        with self.assertRaises(ValueError):change(c,'lead','建单','bad','单','来源','标准','worker','-','本机工程')
        with self.assertRaises(ValueError):change(c,'worker','分区','task-a','1','独立编程','worker','改')
        change(c,'lead','分区','task-a','1','本机工程','lead','需本机')
        with self.assertRaises(ValueError):change(c,'worker','认领','task-a','2','无权限')
        c.execute("update cards set allowed='lead,worker'")
        c.commit()
        with self.assertRaises(ValueError):change(c,'worker','认领','task-a','2','错配')
        change(c,'lead','认领','task-a','2','本机')
        with self.assertRaises(ValueError):change(c,'lead','分区','task-a','3','资料核对','worker','改')
