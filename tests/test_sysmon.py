import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "monitor"))
import sysmon

STAT = "cpu  100 0 100 800 50 0 0 0 0 0\ncpu0 50 0 50 400 25 0 0 0 0 0\n"
MEMINFO = "MemTotal:       16384000 kB\nMemFree:         1024000 kB\nMemAvailable:    8192000 kB\n"


class SysmonTest(unittest.TestCase):
    def test_parse_cpu_times(self):
        self.assertEqual(sysmon.parse_cpu_times(STAT), (850, 1050))

    def test_cpu_percent(self):
        # idle +100 of total +200 -> 50% busy
        self.assertEqual(sysmon.cpu_percent((850, 1050), (950, 1250)), 50.0)
        self.assertEqual(sysmon.cpu_percent((850, 1050), (850, 1050)), 0.0)

    def test_parse_meminfo_and_used_percent(self):
        mem = sysmon.parse_meminfo(MEMINFO)
        self.assertEqual(mem["MemTotal"], 16384000)
        self.assertEqual(sysmon.memory_used_percent(mem), 50.0)

    def test_parse_process_stat_with_spaces_in_comm(self):
        p = sysmon.parse_process_stat("1234 (my proc name) S 1 1234 1234 0 -1 4194304")
        self.assertEqual(p, {"pid": 1234, "comm": "my proc name", "state": "S", "ppid": 1})

    def test_live_snapshot_shape(self):
        snap = sysmon.snapshot()
        self.assertGreater(snap["mem_total_kb"], 0)
        self.assertTrue(0 <= snap["memory_used_percent"] <= 100)
        self.assertGreater(sum(snap["process_states"].values()), 0)


if __name__ == "__main__":
    unittest.main()
