#
# OpenSFP-USB rev2: USB-C orientation lane selector (ip/lane_select.py) and its wiring.
# LFPS stimulus per USB 3.2 6.9 (Polling.LFPS bursts: tBurst ~1 us, tRepeat 6-14 us), scaled.
# MIT License.

import os
import sys
import unittest

from migen import *

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))

from ip.lane_select import LaneSelector

CLK = 1e6 # 1 cycle = 1 us (scaled for simulation).

def lfps(dut, lane, cycles, burst=1, period=10):
    sig = dut.act0 if lane == 0 else dut.act1
    for c in range(cycles):
        yield sig.eq(int((c % period) < burst))
        yield
    yield sig.eq(0)

def run(dut, scenario):
    trace = {"sel": [], "reset": 0, "switches": 0}
    def mon():
        yield "passive"
        while True:
            trace["sel"].append((yield dut.sel))
            trace["reset"] += (yield dut.phy_reset)
            trace["switches"] += (yield dut.switch)
            yield
    run_simulation(dut, [scenario(), mon()])
    return trace

def selector(**kwargs):
    return LaneSelector(CLK, window=200e-6, min_bursts=8, hold=2000e-6, reset_time=4e-6, **kwargs)

class TestLaneSelector(unittest.TestCase):
    def test_stays_on_lane0_with_host_on_lane0(self):
        dut = selector()
        def sc():
            yield from lfps(dut, 0, 3000)
        t = run(dut, sc)
        self.assertEqual(t["switches"], 0)
        self.assertEqual(t["sel"][-1], 0)

    def test_switches_to_lane1_flipped(self):
        dut = selector()
        def sc():
            yield from lfps(dut, 1, 3000)
        t = run(dut, sc)
        self.assertEqual(t["switches"], 1)
        self.assertEqual(t["sel"][-1], 1)
        self.assertTrue(t["reset"] >= 4)

    def test_no_switch_in_u0_then_reinsert_other_orientation(self):
        dut = selector()
        def sc():
            yield from lfps(dut, 0, 500)
            yield dut.u0.eq(1)
            # Crosstalk/noise on the other lane while in U0: ignored.
            yield from lfps(dut, 1, 1000)
            # Unplug, re-plug flipped.
            yield dut.u0.eq(0)
            for _ in range(100):
                yield
            yield from lfps(dut, 1, 3000)
        t = run(dut, sc)
        self.assertEqual(t["switches"], 1)
        self.assertEqual(t["sel"][-1], 1)

    def test_hold_off_then_back(self):
        # Training fails on the new lane (no U0), host still on the first lane: back after the
        # hold-off.
        dut = selector()
        def sc():
            yield from lfps(dut, 1, 600)
            yield from lfps(dut, 0, 4000)
        t = run(dut, sc)
        self.assertEqual(t["switches"], 2)
        self.assertEqual(t["sel"][-1], 0)
        first, second = [i for i in range(1, len(t["sel"])) if t["sel"][i] != t["sel"][i - 1]][:2]
        self.assertGreaterEqual(second - first, 2000)

    def test_lane_force_overrides_auto(self):
        dut = selector()
        def sc():
            yield dut.force.eq(2)
            yield from lfps(dut, 0, 1000)
            yield dut.force.eq(1)
            yield from lfps(dut, 1, 1000)
            yield dut.force.eq(0)
            yield from lfps(dut, 0, 1000)
        t = run(dut, sc)
        self.assertEqual(t["sel"][900], 1)
        self.assertEqual(t["sel"][1900], 0)
        self.assertEqual(t["sel"][-1], 0)

class TestFixedLane(unittest.TestCase):
    """Framework card: lane 1 is an open input, only lane 0 is wired."""
    def noise(self, dut, cycles):
        # Open lane 1: irregular activity, lane 0 silent.
        x = 0x5a5
        for _ in range(cycles):
            x = (x >> 1) ^ (0xb400 if x & 1 else 0)
            yield dut.act1.eq(x & 1)
            yield
        yield dut.act1.eq(0)

    def test_noise_on_open_lane1(self):
        # The automatic selector leaves lane 0 (the reason for fixed=0) ...
        auto = selector()
        t = run(auto, lambda: self.noise(auto, 3000))
        self.assertEqual(t["sel"][-1], 1)
        # ... the fixed one never does, and never resets the PHY.
        card = selector(fixed=0)
        t = run(card, lambda: self.noise(card, 3000))
        self.assertEqual((t["switches"], t["reset"], max(t["sel"])), (0, 0, 0))

    def test_lane_force_and_u0_ignored(self):
        dut = selector(fixed=0)
        def sc():
            for force in (2, 1, 3, 0):
                yield dut.force.eq(force)
                yield from self.noise(dut, 500)
            yield dut.u0.eq(1)
            yield from lfps(dut, 1, 500)
            yield dut.u0.eq(0)
            yield from lfps(dut, 1, 2500)
        t = run(dut, sc)
        self.assertEqual((t["switches"], t["reset"], max(t["sel"])), (0, 0, 0))

class TestLaneSelectWiring(unittest.TestCase):
    def test_framework_card_images_fix_lane0(self):
        import ncm_bridge as nb
        from bringup import BringupSoC
        nb.gw5at15_liteeth()
        csr = open(nb.REV2_QUAD_CSR).read()
        card = nb.CONFIGS["framework_card"]
        self.assertIsNone(nb.REVA.fixed_lane)
        self.assertEqual(nb.NCMBridge(nb.Platform(), cfg=card, csr_config=csr).lane_select.fixed, 0)
        self.assertEqual(BringupSoC(nb.Platform(), "usbloop", fixed_lane=0).lane_select.fixed, 0)

    def test_gtr12_lane1_ports_and_upar(self):
        # Elaborate the product top and check the quad instance drives lane 1 from the PHY.
        import ncm_bridge as nb
        nb.gw5at15_liteeth()
        top = nb.NCMBridge(nb.Platform(), cfg=nb.REVA, eth_lane=2,
            csr_config=open(nb.REV2_QUAD_CSR).read())
        p = top.usb3_serdes_raw.gtr12.gtr12_params
        self.assertIs(p["i_FABRIC_LN1_TXDATA_I"], p["i_FABRIC_LN0_TXDATA_I"])
        self.assertIn("o_FABRIC_LN1_RXDATA_O", p)
        self.assertEqual(len(top.usb3_serdes_raw.upar_ports), 2)

if __name__ == "__main__":
    unittest.main()
