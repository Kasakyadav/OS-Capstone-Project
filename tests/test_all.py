"""Phase 4: valid, invalid and boundary tests for every module."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from modules import scheduler, memory, deadlock, disk, sysinfo
from modules.scheduler import Process
from modules.utils import ValidationError, parse_int_list

P = [Process("P1", 0, 8, 3), Process("P2", 1, 4, 1), Process("P3", 2, 9, 4),
     Process("P4", 3, 5, 2), Process("P5", 6, 2, 5)]
AVAIL = [3, 3, 2]
MAXM = [[7, 5, 3], [3, 2, 2], [9, 0, 2], [2, 2, 2], [4, 3, 3]]
ALLOC = [[0, 1, 0], [2, 0, 0], [3, 0, 2], [2, 1, 1], [0, 0, 2]]
REFS = [7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2, 1, 2, 0, 1, 7, 0, 1]


class TestScheduler(unittest.TestCase):
    def test_fcfs_order_and_wait(self):
        r = scheduler.fcfs(P)
        self.assertEqual([g[0] for g in r["gantt"]], ["P1", "P2", "P3", "P4", "P5"])
        self.assertEqual(r["summary"]["avg_waiting"], 11.0)

    def test_srtf_beats_fcfs(self):
        self.assertLess(scheduler.srtf(P)["summary"]["avg_waiting"],
                        scheduler.fcfs(P)["summary"]["avg_waiting"])

    def test_priority_picks_highest_first_after_p1(self):
        self.assertEqual(scheduler.priority(P)["gantt"][1][0], "P2")

    def test_round_robin_response_better_than_fcfs(self):
        self.assertLess(scheduler.round_robin(P, 2)["summary"]["avg_response"],
                        scheduler.fcfs(P)["summary"]["avg_response"])

    def test_idle_gap_handled(self):
        r = scheduler.fcfs([Process("A", 5, 2)])
        self.assertEqual(r["gantt"][0][0], "IDLE")

    def test_single_process_boundary(self):
        r = scheduler.round_robin([Process("A", 0, 3)], 10)
        self.assertEqual(r["rows"][0]["waiting"], 0)

    def test_invalid_burst(self):
        with self.assertRaises(ValidationError):
            scheduler.fcfs([Process("A", 0, 0)])

    def test_negative_arrival(self):
        with self.assertRaises(ValidationError):
            scheduler.sjf([Process("A", -1, 3)])

    def test_duplicate_pid(self):
        with self.assertRaises(ValidationError):
            scheduler.fcfs([Process("A", 0, 3), Process("A", 1, 3)])

    def test_bad_quantum(self):
        with self.assertRaises(ValidationError):
            scheduler.round_robin(P, 0)

    def test_empty_list(self):
        with self.assertRaises(ValidationError):
            scheduler.fcfs([])


class TestMemory(unittest.TestCase):
    def test_textbook_fault_counts(self):
        self.assertEqual(memory.fifo(REFS, 3)["faults"], 15)
        self.assertEqual(memory.lru(REFS, 3)["faults"], 12)
        self.assertEqual(memory.optimal(REFS, 3)["faults"], 9)

    def test_optimal_is_never_worse(self):
        for f in range(1, 8):
            o = memory.optimal(REFS, f)["faults"]
            self.assertLessEqual(o, memory.fifo(REFS, f)["faults"])
            self.assertLessEqual(o, memory.lru(REFS, f)["faults"])

    def test_one_frame_boundary(self):
        self.assertEqual(memory.fifo([1, 1, 2, 2], 1)["faults"], 2)

    def test_frames_ge_unique_pages(self):
        self.assertEqual(memory.lru(REFS, 20)["faults"], len(set(REFS)))

    def test_invalid_frames(self):
        with self.assertRaises(ValidationError):
            memory.fifo(REFS, 0)

    def test_negative_page(self):
        with self.assertRaises(ValidationError):
            memory.lru([1, -2], 2)

    def test_empty_refs(self):
        with self.assertRaises(ValidationError):
            memory.optimal([], 3)

    def test_best_fit_allocates_all(self):
        r = memory.allocate([100, 500, 200, 300, 600], [212, 417, 112, 426], "best")
        self.assertEqual(r["unallocated"], [])

    def test_first_fit_leaves_one(self):
        r = memory.allocate([100, 500, 200, 300, 600], [212, 417, 112, 426], "first")
        self.assertEqual(r["unallocated"], ["P4"])

    def test_bad_strategy(self):
        with self.assertRaises(ValidationError):
            memory.allocate([10], [5], "random")


class TestDeadlock(unittest.TestCase):
    def test_safe_sequence(self):
        safe, seq, _ = deadlock.safety(AVAIL, ALLOC, MAXM)
        self.assertTrue(safe)
        self.assertEqual(seq, ["P1", "P3", "P4", "P0", "P2"])

    def test_request_granted(self):
        ok, _ = deadlock.request_resources(1, [1, 0, 2], AVAIL, ALLOC, MAXM)
        self.assertTrue(ok)

    def test_request_unsafe_denied(self):
        ok, msg = deadlock.request_resources(0, [3, 3, 0], AVAIL, ALLOC, MAXM)
        self.assertFalse(ok)
        self.assertIn("UNSAFE", msg)

    def test_request_exceeds_need(self):
        ok, msg = deadlock.request_resources(1, [5, 0, 0], AVAIL, ALLOC, MAXM)
        self.assertFalse(ok)
        self.assertIn("maximum", msg)

    def test_request_exceeds_available(self):
        ok, msg = deadlock.request_resources(0, [0, 0, 3], [0, 0, 2], ALLOC, MAXM)
        self.assertFalse(ok)

    def test_detects_deadlock(self):
        alloc = [[0, 1, 0], [2, 0, 0], [3, 0, 3], [2, 1, 1], [0, 0, 2]]
        req = [[0, 0, 0], [2, 0, 2], [0, 0, 1], [1, 0, 0], [0, 0, 2]]
        self.assertEqual(deadlock.detect([0, 0, 0], alloc, req), ["P1", "P2", "P3", "P4"])

    def test_no_deadlock(self):
        self.assertEqual(deadlock.detect([1, 1], [[1, 0], [0, 1]], [[0, 1], [1, 0]]), [])

    def test_invalid_matrix_shape(self):
        with self.assertRaises(ValidationError):
            deadlock.safety([1, 1], [[1, 0, 0]], [[2, 2]])

    def test_alloc_exceeds_max(self):
        with self.assertRaises(ValidationError):
            deadlock.safety([1], [[5]], [[2]])

    def test_invalid_pid(self):
        with self.assertRaises(ValidationError):
            deadlock.request_resources(9, [0, 0, 0], AVAIL, ALLOC, MAXM)


class TestDisk(unittest.TestCase):
    Q = [98, 183, 37, 122, 14, 124, 65, 67]

    def test_known_totals(self):
        self.assertEqual(disk.fcfs(53, self.Q, 200)["movement"], 640)
        self.assertEqual(disk.sstf(53, self.Q, 200)["movement"], 236)
        self.assertEqual(disk.scan(53, self.Q, 200)["movement"], 331)
        self.assertEqual(disk.look(53, self.Q, 200)["movement"], 299)

    def test_sstf_beats_fcfs(self):
        self.assertLess(disk.sstf(53, self.Q, 200)["movement"], disk.fcfs(53, self.Q, 200)["movement"])

    def test_single_request_boundary(self):
        self.assertEqual(disk.scan(10, [10], 50)["movement"], 0)

    def test_request_at_last_cylinder(self):
        self.assertEqual(disk.fcfs(0, [199], 200)["movement"], 199)

    def test_out_of_range_request(self):
        with self.assertRaises(ValidationError):
            disk.fcfs(53, [200], 200)

    def test_bad_head(self):
        with self.assertRaises(ValidationError):
            disk.sstf(-1, [5], 200)

    def test_empty_queue(self):
        with self.assertRaises(ValidationError):
            disk.look(5, [], 200)


class TestUtilsAndBash(unittest.TestCase):
    def test_parse_ok(self):
        self.assertEqual(parse_int_list("1, 2 3"), [1, 2, 3])

    def test_parse_garbage(self):
        with self.assertRaises(ValidationError):
            parse_int_list("1 two 3")

    def test_parse_minimum(self):
        with self.assertRaises(ValidationError):
            parse_int_list("1 -2", minimum=0)

    def test_bash_integration(self):
        info = sysinfo.collect()
        self.assertIn("DISK_TOTAL_KB", info)
        self.assertIn(sysinfo.disk_analysis(info)["status"], ("OK", "WARNING", "CRITICAL"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
