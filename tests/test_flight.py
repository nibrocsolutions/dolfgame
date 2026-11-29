import math

from app.course import HOLES
from app.discs import BAG, DISCS
from app.flight import TRUNK_RADIUS, _tree_hit, ground_height, simulate, travel


def test_a_driver_outruns_a_mid_and_a_putter():
    driver = travel(DISCS["destroyer"], 1, "flat")
    mid = travel(DISCS["mako3"], 1, "flat")
    putter = travel(DISCS["aviar"], 1, "flat")
    assert driver > mid > putter
    assert putter > 35
    assert mid > 70
    assert driver > 100


def test_hyzer_finishes_left_of_anhyzer():
    def finish(name, release):
        shot = simulate(DISCS[name], (0, 0), math.pi / 2, 1, release, _flat())
        return shot["x"]

    assert finish("roc3", "hyzer") < finish("roc3", "flat") < finish("roc3", "anhyzer")
    assert finish("leopard3", "flat") > finish("mako3", "flat") + 8
    assert abs(finish("mako3", "flat")) < 8


def test_a_trunk_stops_the_disc_the_whole_way_up():
    assert _tree_hit(0.1, 12.0, 24.0, 0.0, [(0.0, 12.0, 4.0)]) is not None
    assert _tree_hit(TRUNK_RADIUS + 0.4, 12.0, 2.0, 0.0, [(0.0, 12.0, 6.0)]) is None
    hole = _flat()
    hole["trees"] = ((0.15, 16.0, 4.0),)
    assert simulate(DISCS["mako3"], (0, 0), math.pi / 2, 1, "flat", hole)["hit_tree"]
    hole["trees"] = ((3.2, 16.0, 4.0),)
    assert not simulate(DISCS["mako3"], (0, 0), math.pi / 2, 1, "flat", hole)["hit_tree"]


def test_the_edge_of_the_map_is_rough_not_a_cliff():
    hole = HOLES[0]
    minx, miny, maxx, maxy = hole["bounds"]
    from app.flight import zone

    assert zone(hole, maxx + 10, maxy + 10) == "safe"
    assert zone(hole, maxx + 80, maxy) == "ob"
    road = HOLES[7]
    assert zone(road, 0, 145) == "ob"


def test_the_bag_mixes_innova_and_mvp():
    brands = {disc.brand for disc in BAG}
    assert brands == {"Innova", "MVP"}
    kinds = {disc.kind for disc in BAG}
    assert kinds == {"putter", "midrange", "driver"}
    assert sum(1 for disc in BAG if disc.kind == "putter" and disc.brand == "Innova") >= 2
    assert sum(1 for disc in BAG if disc.kind == "putter" and disc.brand == "MVP") >= 2
    assert sum(1 for disc in BAG if disc.kind == "driver" and disc.brand == "Innova") >= 4
    assert sum(1 for disc in BAG if disc.kind == "driver" and disc.brand == "MVP") >= 4


def test_a_throw_carries_on_the_mountain():
    from app.course import all_courses

    crown = all_courses()["stone-crown"]["holes"]
    for hole in crown:
        assert hole["flight_scale"] < 1
        assert hole["elevation"] == 0 or abs(hole["elevation"]) >= 3
        tee, basket = hole["tee"], hole["basket"]
        angle = math.atan2(basket[1] - tee[1], basket[0] - tee[0])
        for name, power, minimum in (("destroyer", 1.0, 70), ("mako3", 0.5, 40)):
            shot = simulate(DISCS[name], tee, angle, power, "flat", hole)
            flown = math.hypot(shot["x"] - tee[0], shot["y"] - tee[1])
            assert flown > minimum, hole["name"]
            for x, y, z in shot["samples"]:
                assert z >= ground_height(hole, x, y) - 0.05


def test_the_opening_throw_is_not_cut_short():
    hole = HOLES[0]
    tee, basket = hole["tee"], hole["basket"]
    angle = math.atan2(basket[1] - tee[1], basket[0] - tee[0])
    for name, power, minimum in (("mako3", 1.0, 50), ("mako3", 0.46, 30), ("destroyer", 1.0, 40)):
        shot = simulate(DISCS[name], tee, angle, power, "flat", hole)
        flown = math.hypot(shot["x"] - tee[0], shot["y"] - tee[1])
        assert flown > minimum


def test_a_short_throw_finds_the_creek_and_a_mid_carries_it():
    hole = HOLES[2]
    wet = False
    for power in (0.25, 0.35, 0.45, 0.55, 0.65):
        shot = simulate(DISCS["aviar"], hole["tee"], math.pi / 2, power, "flat", hole)
        if shot["result"] == "water":
            wet = True
            break
    assert wet
    carried = simulate(DISCS["mako3"], hole["tee"], math.pi / 2, 1, "flat", hole)
    assert carried["result"] != "water"
    assert carried["y"] > 42


def _flat():
    return {
        "tee": (0.0, 0.0),
        "basket": (0.0, 400.0),
        "elevation": 0.0,
        "trees": (),
        "water": (),
        "ob": (),
        "dry": (),
        "bounds": (-200.0, -40.0, 200.0, 500.0),
        "wind": (0.0, 0.0),
    }
