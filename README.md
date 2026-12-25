# RL Flying Car

**A flying car that learns to fly with reinforcement learning, in a 3D physics simulation.**

▶ **[Watch the film on YouTube](https://youtu.be/Pz_BUPuCO60)** (5 min, in Korean)

The car has ten cold-gas nozzles and no wings, and nobody shows it how to fly. It earns points for getting closer to the goal and loses them for hitting things, and 512 copies of it try at the same time.

This repository holds the whole project: the physics simulator (C++), the PPO trainer (PyTorch), the 3D scenes (Blender, by script) and the edit of the film (Python).

<p align="center"><a href="https://youtu.be/Pz_BUPuCO60"><img src="docs/media/hero.gif" width="720" alt="The car rolls onto its side and flies through a 1.72 m gap between two buildings"></a></p>
<p align="center"><em>The car is 2.00 m wide. The gap is 1.72 m.</em></p>

> This is an independent fan project, not affiliated with or endorsed by Tesla. It was inspired by the public demonstration of the next-generation Roadster. Every picture is rendered from a model built in code, and none of the footage shows a real car.

## Six tasks

<table>
<tr>
<td width="33%" align="center"><img src="docs/media/hover.gif" width="100%" alt="512 cars take off, hover and land"><br><b>Hover</b>: climb to 4 m, hold for 2 s, land</td>
<td width="33%" align="center"><img src="docs/media/ramp.gif" width="100%" alt="The car drives up a curved wall until it hangs upside down, then drops off and lands"><br><b>Wall ride</b>: drive up a ramp until it is upside down, let go, land on the wheels</td>
<td width="33%" align="center"><img src="docs/media/kickflip.gif" width="100%" alt="The car rolls a full turn while flying over a truck and four cars"><br><b>Kickflip</b>: one full roll over a truck and four cars</td>
</tr>
<tr>
<td width="33%" align="center"><img src="docs/media/gap.gif" width="100%" alt="A stream of cars flies through the gap between two buildings"><br><b>Gap</b>: fly through a gap narrower than the car</td>
<td width="33%" align="center"><img src="docs/media/holes.gif" width="100%" alt="The car passes three walls with car-shaped holes at different angles"><br><b>Holes</b>: three walls, each hole turned a different way</td>
<td width="33%" align="center"><img src="docs/media/parking.gif" width="100%" alt="The car lands in a tight parking space between two cars"><br><b>Parallel parking</b>: from above, into a 5.5 m space</td>
</tr>
</table>

The gap picture shows many flights of the same network on top of each other, started at different times.

## Learning to hover

One generation is 512 cars that start together and fly until the clock runs out, followed by one update of the network.

<table>
<tr>
<td width="33%" align="center"><img src="docs/media/gen001.gif" width="100%" alt="Generation 1: almost every car crashes"><br><b>Generation 1</b><br>Most of them crash</td>
<td width="33%" align="center"><img src="docs/media/gen025.gif" width="100%" alt="Generation 25: every car takes off, tips over and crashes"><br><b>Generation 25</b><br>They found the throttle, and all of them crash</td>
<td width="33%" align="center"><img src="docs/media/hover.gif" width="100%" alt="Generation 75: all cars hover and land"><br><b>Generation 75</b><br>All 512 land</td>
</tr>
</table>

Over all tasks and all failed experiments, the film took 27,730 generations, 14.2 million flights and 7.3 million crashes, or about 712 days of simulated flying.

## What went wrong

<table>
<tr>
<td width="50%" align="center"><img src="docs/media/wheelie.gif" width="100%" alt="Hundreds of cars stand on their rear wheels"><br>The wheelie loophole</td>
<td width="50%" align="center"><img src="docs/media/fail_gap.gif" width="100%" alt="The car wedges itself between the two buildings"><br>Turned too late for the gap</td>
</tr>
<tr>
<td width="50%" align="center"><img src="docs/media/fail_hole.gif" width="100%" alt="The car hits the wall next to the hole and falls into the pool"><br>Missed the hole</td>
<td width="50%" align="center"><img src="docs/media/fail_parking.gif" width="100%" alt="Two cars come down on top of parked cars"><br>Parked, technically</td>
</tr>
</table>

The best failures came from my reward function. The cars did what they were paid for, which was not always what I meant.

- **The strike.** Crashing cost more than flying paid, so all 512 cars stayed on the ground. I added a penalty for having three or more wheels on the ground.
- **The wheelie.** The cars lifted the front wheels and stood on the other two. Now any wheel on the ground costs points.
- **The dive.** In the kickflip, getting closer to the landing spot paid points all the way down. The fastest way to collect them was to do the full roll and then fly straight into the ground. There is no progress reward during landing any more.
- **The half roll.** With only three checkpoints around the roll, the shortest way to the next one was to roll back. Five checkpoints, 72° to 81° apart, leave only one way round.

The current rewards are in `control()` in [`sim/flysim.cpp`](sim/flysim.cpp), and the tasks are in [`src/levels.py`](src/levels.py). The `flipram` level still contains the dive mistake, so you can watch it happen.

## The car

<p align="center"><img src="docs/media/xray.jpg" width="640" alt="See-through car: two nitrogen tanks feed four rear nozzles, four floor nozzles and two side nozzles"></p>

| | |
|---|---|
| Mass | 1,700 kg, plus 300 kg of compressed nitrogen |
| Rear nozzles | 4 × 20 kN |
| Floor nozzles | 4 × 12 kN (my assumption) |
| Front side nozzles | 2 × 5 kN (my assumption) |
| Suction fans | 46 kN, about 4.7 tonnes. They hold the car on the wall |
| Hover time on a full tank | about 8 s |

The weight, the rear thrust, the tank and the fans follow published figures ([references](#references)).

The simulator is a rigid-body model written for this project. It covers nozzle lag, falling tank pressure, drag, sprung wheels with tyre friction, body contacts, suction and floating in water. It runs at 240 Hz and reaches about 1.6 million physics steps per second on an Apple M5 Max. The network decides 30 times a second. It sees 60 numbers, such as the direction to the next two checkpoints, speed, rotation, nozzle state and fuel. It sets 12 outputs: ten valves, the wheel drive and the fans. It has two hidden layers of 256 units.

## Quick start

You need a Mac with Apple silicon, Xcode command line tools, [uv](https://docs.astral.sh/uv/) and ffmpeg. The simulator uses Grand Central Dispatch and the renders use Metal, so it does not run on Linux or Windows as it is.

```bash
uv venv --python 3.13 && uv pip install -r requirements.txt
sh sim/build.sh                       # compiles the simulator
cd src
../.venv/bin/python test_sim.py       # compares the physics with numbers worked out by hand
```

Teach 512 cars to hover, then fly the result:

```bash
../.venv/bin/python train.py --level hover --gens 400 --until .98 --out ../data/v5_hover
../.venv/bin/python record.py hover ../data/v5_hover/last.pt --greedy
```

Train everything:

```bash
zsh train_all.sh v5
```

Hovering comes first. The other tasks continue from that network in parallel, and the kickflip continues from the gap. It takes about 8 minutes on an Apple M5 Max. One run with seed 1 gave:

| Task | Generations from zero | Cars that finish |
|---|---|---|
| Hover | 101 | 99.8 % |
| Wall ride | 175 | 99.4 % |
| Parallel parking | 228 | 99.5 % |
| Gap | 522 | 99.4 % |
| Kickflip | 644 | 99.6 % |
| Holes | 801 | 0.0 % |

The last column is the average of the last ten generations, with the random noise used for exploration switched on. The kickflip also counts the gap, because it starts from that network.

The holes are not solved by this short recipe: the cars fly through all three walls, then crash instead of landing. The network in the film got there through several more rounds of reward changes.

Training depends on luck. With other seeds the same settings can get stuck: hovering worked with two of three seeds, and parking with one of three. If a task stops improving, try another `--seed`.

The seventh level, `form`, flies the 512 cars into the word at the end of the film. Its log always says 0 %, because the goal is to hold a position until the time runs out.

## Rendering a flight

This renders the wall ride with a network you trained yourself, as a small preview:

```bash
sh blender/build_assets.sh                                         # models and textures, about 20 s
(cd src && ../.venv/bin/python flights.py hov_hero ramp_hero)      # record the flights
(cd src && ../.venv/bin/python plumes.py ramp)                     # simulate the nitrogen
.venv/bin/python src/farm.py low only=r5                           # Blender Cycles -> out/low/r5
.venv/bin/python edit/comp.py low r5                               # grade and graphics -> out/low/clips/r5.mp4
```

The generation counter and the success curve on screen come from `edit/stats.json`, which holds the film's own training run. They do not change with your network.

The film has 67 shots. They are listed in [`edit/timeline.py`](edit/timeline.py) and built in [`blender/shots.py`](blender/shots.py). The final frames were rendered at 1080p, and the shots with 512 cars at 4K, because the thin outlines of distant cars flicker at 1080p.

## Screenshots from the film

<table>
<tr>
<td width="50%" align="center"><img src="docs/media/film_brain.jpg" width="100%" alt="Film frame: what the network sees"></td>
<td width="50%" align="center"><img src="docs/media/film_hover.jpg" width="100%" alt="Film frame: generation 75, all cars landed"></td>
</tr>
<tr>
<td width="50%" align="center"><img src="docs/media/film_ramp.jpg" width="100%" alt="Film frame: the car hangs upside down on the ramp"></td>
<td width="50%" align="center"><img src="docs/media/film_kickflip.jpg" width="100%" alt="Film frame: the car in the middle of the kickflip"></td>
</tr>
</table>

The film is in Korean. The shop signs in the street are reinforcement-learning jokes, such as the Reward Function Clinic (보상함수 한의원) and the Convergence Study Room (수렴 독서실).

<p align="center"><img src="docs/media/finale.gif" width="480" alt="512 cars form the Korean word for subscribe, then run out of nitrogen and fall"></p>
<p align="center"><em>The last shot: 512 cars spell 구독 ("subscribe") until the nitrogen runs out.</em></p>

## Layout

| Folder | Contents |
|---|---|
| `sim/` | Flight simulator and nitrogen plume simulator (C++) |
| `src/` | Tasks (`levels.py`), PPO (`train.py`), flight recordings (`flights.py`, `clips.py`, `formation.py`), gas and water (`plumes.py`, `waters.py`), render queue (`farm.py`), flicker checks |
| `blender/` | Car, sets and vehicles, all modelled by script, and every shot |
| `edit/` | Cut list, on-screen graphics, colour grade, subtitles |
| `audio/` | Narration script, and synthesized music and sound effects |

## Not included

- **The rendered frames and the flight recordings.** They take up about 78 GB. The film itself is [on YouTube](https://youtu.be/Pz_BUPuCO60).
- **The trained networks.** The networks in the film went through several rounds of reward changes, each continuing from the one before. `train_all.sh` is a shorter recipe for the same tasks. `src/flights.py` lists the film's own runs, so rendering every shot needs replacements for them.
- **The narration recordings.** The narrator is a synthetic copy of my own voice. The script and the word timings are here, the audio is not.

## References

- [Electrek: technical look at the next-gen Roadster](https://electrek.co/2026-10-15/an-updated-technical-look-at-teslas-kick-flipping-0-60-in-1s-next-gen-roadster/)
- [EVXL: Roadster stunts, the physics](https://evxl.co/2026/10/23/tesla-roadster-stunts-physics-engineering-explained-base-car/)
- [Drive Tesla Canada: Roadster specifications](https://driveteslacanada.ca/news/tesla-roadster-specifications-new-details-2026/)
- [Wikipedia: Tesla Roadster (second generation)](https://en.wikipedia.org/wiki/Tesla_Roadster_(second_generation))
- Schulman et al., [Proximal Policy Optimization Algorithms](https://arxiv.org/abs/1707.06347), 2017
