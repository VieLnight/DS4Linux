import math
import sys

from ds4linux.mapper import radial_deadzone, shape_trigger


def main() -> int:
    assert radial_deadzone(0.0, 0.0, 0.1, 0.0) == (0.0, 0.0)
    assert radial_deadzone(0.05, 0.0, 0.1, 0.0) == (0.0, 0.0)
    x, y = radial_deadzone(0.55, 0.0, 0.1, 0.0)
    assert 0.4 < x < 0.6 and abs(y) < 1e-9
    assert shape_trigger(0.0, {"deadzone": {"trigger": 0.1}}) == 0.0
    assert abs(shape_trigger(0.55, {"deadzone": {"trigger": 0.1}}) - 0.5) < 1e-9
    print("mapper ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
