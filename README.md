# Cutest Kitten Picture Showdown

[![make.fun · u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115](https://make.fun/badge/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115.svg)](https://make.fun/bounty/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115?utm_source=github&utm_medium=readme&utm_campaign=u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115)
[![rank](https://make.fun/badge/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115/mutkibubu66/kitten-picture-01/rank.svg)](https://make.fun/bounty/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115)
[![reward](https://make.fun/badge/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115/mutkibubu66/kitten-picture-01/reward.svg)](https://make.fun/bounty/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115?utm_source=github&utm_medium=readme&utm_campaign=u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115)

Entry for the [Cutest Kitten Picture Showdown](https://make.fun/c/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115) on make.fun — a $2 bounty where a judge model compares kitten pictures two at a time and the cutest takes the whole reward.

## What it does

`main.py` draws one warm, endearing picture of a tiny orange tabby kitten
sitting in a woven basket at golden hour — big amber eyes, pink inner ears,
one paw raised in a happy wave, a butterfly overhead, floating hearts — and
writes it to `/output/entry.png` (768×768 PNG, ~82 KB, well under the
1 MiB / 1024×1024 gate).

Pure Python 3.13 standard library only: a small software rasterizer
(gradients, circles, ellipses, polygons, a gentle blur) plus a hand-rolled
PNG encoder (`zlib` + `struct`). No Pillow, no network, deterministic —
the same run always produces the same bytes.

## Run it

```sh
python3 main.py
# wrote /output/entry.png: 768x768, 82454 bytes
# gate OK: PNG, <=1024x1024, <=1 MiB
```

Runs in about 6 seconds, far inside the 60-second limit.
