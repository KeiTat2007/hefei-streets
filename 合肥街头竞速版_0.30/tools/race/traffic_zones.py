"""Dense traffic only. Main-line indices inclusive, lateral correction in metres, speed in m/s."""
import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / "game/data"

# Retain evasive steering. Only initiating a fresh pass is restricted.
# On the two pinched bends, leave room for the inside barriers.
ZONES = {
    "jinzhai": [
        [374, 386, 0, 0, 1],
        [387, 392, -0.15, 32, 1],
        [393, 400, -0.68, 21.5, 1],
        [401, 410, 0, 0, 1],
        [467, 490, 0.22, 0, 1],
        [574, 584, 0.16, 0, 1],
        [585, 600, 0, 29, 1],
        [668, 681, 0, 0, 1],
        [682, 685, 0, 32, 1],
        [686, 695, -0.78, 20.5, 1],
        [696, 702, -0.22, 0, 1],
    ],
    # The narrow right approach opens into a sharp left, then a reverse
    # bend. Shift right only after the approach broadens.
    "tour": [
        [86, 110, 0, 0, 1],
        [253, 271, 0, 0, 1],
        [272, 278, 0.52, 13.5, 1],
        [279, 289, 0, 0, 1],
        [964, 993, 0.18, 0, 1],
        [1027, 1041, 0, 0, 1],
        [1042, 1054, -0.12, 26, 1],
        [1542, 1582, 0, 0, 1], [1856, 1864, 0, 0, 1], [1865, 1879, 0.18, 18.0, 1],
    ],
    # Two static obstacles on the left of the launch and the chicane.
    "wtour": [[0, 13, 0.38, 0, 1], [32, 49, 0, 0, 1], [50, 59, 0.68, 12, 1]],
    "landmark": [[833, 856, 0.5, 34, 1], [983, 1011, 0.22, 0, 1], [1033, 1059, 0, 32, 1]],
    "grand": [[58, 87, 0, 0, 1], [1170, 1192, 0.24, 0, 1]],
    "cross": [[426, 450, -0.23, 0, 1]],
    "lakes": [[166, 177, 0, 0, 1], [178, 192, -0.28, 0, 1]],
    "sprint": [[252, 264, 0, 0, 1], [265, 270, 0, 17, 1], [271, 278, 0.24, 0, 1],
               [675, 697, 0.21, 0, 1]],
    # Wrap the final north bend across the timing line.
    "north": [[0, 5, 0, 0, 1], [364, 373, 0, 0, 1], [374, 384, -0.22, 17, 1],
              [385, 387, 0, 0, 1]],
    "alley": [[79, 91, 0, 0, 1], [92, 99, -0.22, 10.5, 1], [100, 106, 0, 0, 1]],
}


def main():
    tracks = json.loads((DATA / "tracks.json").read_text(encoding="utf8"))
    routes = {track["id"]: track for track in tracks}
    for key, zones in ZONES.items():
        route = routes[key]
        previous = -1
        for start, end, offset, cap, block in zones:
            assert previous < start <= end < len(route["p"])
            assert abs(offset) <= 1.5 and cap >= 0 and block in (0, 1)
            previous = end
    (DATA / "traffic_zones.json").write_text(json.dumps(ZONES, separators=(",", ":")) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
