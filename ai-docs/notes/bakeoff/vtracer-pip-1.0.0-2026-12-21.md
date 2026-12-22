# VTracer 1.0.0 from pip against 0.6.15 (2026-12-21)

Questions: does the stable pip package keep the scores measured on 1.0.0-alpha.4's CLI, and should `poster` become the photo default? Script: [bakeoff_vtracer_pip.py](bakeoff_vtracer_pip.py), run with one Python 3.14 environment per version (Windows). Scores from `phw vcheck`; "pass" is phw's own bar (overlap, node, path and colour budgets, no self-intersections).

Answers:

- The default output of 1.0.0 equals 0.6.15 on all four images: same overlap, nodes, paths and colours. `phw trace` needs no change of settings.
- `Config.poster()` differs from the default in one value, `color_precision` 8 instead of 6. It is not a better photo default: on 13 photos it raised overlap on 10 and lowered it on one (mean 0.851 to 0.896), but passed on 2 against 6, because more regions mean more self-intersecting paths (11 photos against 6) and 21 percent more nodes. The own tracer passed on 7 with a mean overlap of 0.820.
- `--vt-opts '{"color_precision": 8}'` gives the poster result through `trace`. That option and `{"colormode": "binary"}` crash the 0.6.15 binding on Python 3.14 (exit 3221225477, the own tracer takes over) and run on 1.0.0. Binary on the line art: overlap 0.958 with 79 nodes, against 522 for the default and 197 for the own tracer.

## The bake-off images

| image | tracer | overlap | pass | nodes | paths | colours |
|---|---|---|---|---|---|---|
| logo | VTracer 0.6.15 default | 0.980 | yes | 56 | 6 | 6 |
| logo | VTracer 1.0.0 default | 0.980 | yes | 56 | 6 | 6 |
| logo | own tracer | 0.986 | yes | 31 | 3 | 3 |
| logo | VTracer 1.0.0 `Config.poster()` | 0.980 | yes | 84 | 8 | 7 |
| logo | VTracer 1.0.0 `Config.photo()` | 0.967 | no | 151 | 6 | 5 |
| logo | VTracer 1.0.0 `Config.bw()` | 0.558 | no | 28 | 1 | 1 |
| icon | VTracer 0.6.15 default | 0.977 | yes | 93 | 5 | 5 |
| icon | VTracer 1.0.0 default | 0.977 | yes | 93 | 5 | 5 |
| icon | own tracer | 0.982 | yes | 55 | 5 | 5 |
| icon | VTracer 1.0.0 `Config.poster()` | 0.977 | yes | 93 | 5 | 5 |
| icon | VTracer 1.0.0 `Config.photo()` | 0.966 | no | 138 | 5 | 5 |
| icon | VTracer 1.0.0 `Config.bw()` | 0.249 | no | 8 | 1 | 1 |
| lineart | VTracer 0.6.15 default | 0.951 | yes | 522 | 37 | 32 |
| lineart | VTracer 1.0.0 default | 0.951 | yes | 522 | 37 | 32 |
| lineart | own tracer | 0.968 | yes | 197 | 3 | 3 |
| lineart | VTracer 1.0.0 `Config.poster()` | 0.946 | yes | 655 | 54 | 41 |
| lineart | VTracer 1.0.0 `Config.photo()` | 0.942 | yes | 384 | 7 | 5 |
| lineart | VTracer 1.0.0 `Config.bw()` | 0.959 | yes | 79 | 1 | 1 |
| photo | VTracer 0.6.15 default | 0.840 | yes | 9372 | 780 | 779 |
| photo | VTracer 1.0.0 default | 0.840 | yes | 9372 | 780 | 779 |
| photo | own tracer | 0.804 | yes | 6870 | 32 | 32 |
| photo | VTracer 1.0.0 `Config.poster()` | 0.884 | yes | 12158 | 922 | 920 |
| photo | VTracer 1.0.0 `Config.photo()` | 0.764 | no | 4767 | 142 | 142 |
| photo | VTracer 1.0.0 `Config.bw()` | 0.191 | no | 1067 | 19 | 1 |

## Thirteen photos

scikit-image's sample photos and micrographs, longest side 256 px. Each cell: overlap, pass or fail, nodes.

| photo | 1.0.0 default | 1.0.0 `poster` | own tracer |
|---|---|---|---|
| astronaut | 0.840 pass, 9372 | 0.884 pass, 12158 | 0.804 pass, 6870 |
| camera | 0.952 pass, 5877 | 0.954 fail, 7386 | 0.834 pass, 11391 |
| chelsea | 0.946 pass, 9891 | 0.966 fail, 11292 | 0.926 pass, 7456 |
| coffee | 0.889 fail, 6959 | 0.908 fail, 8030 | 0.839 fail, 5438 |
| coins | 0.655 fail, 4683 | 0.932 fail, 8838 | 0.793 fail, 10657 |
| grass | 0.751 fail, 26712 | 0.752 fail, 26536 | 0.685 fail, 25733 |
| gravel | 0.790 fail, 25259 | 0.791 fail, 26169 | 0.701 fail, 25190 |
| hubble_deep_field | 0.911 pass, 1001 | 0.900 fail, 8747 | 0.911 pass, 1893 |
| ihc | 0.878 fail, 20468 | 0.878 fail, 20443 | 0.639 fail, 19467 |
| moon | 0.989 pass, 760 | 0.996 fail, 2871 | 0.986 pass, 4985 |
| motorcycle_left | 0.804 pass, 9549 | 0.806 pass, 11395 | 0.727 fail, 6441 |
| retina | 0.910 fail, 2657 | 0.975 fail, 3974 | 0.899 pass, 4995 |
| rocket | 0.753 fail, 3381 | 0.910 fail, 4800 | 0.920 pass, 3257 |
