[![make.fun · news-image-20261129](https://make.fun/badge/news-image-20261129.svg)](https://make.fun/bounty/news-image-20261129?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261129)
[![rank](https://make.fun/badge/news-image-20261129/akuraposo/news-image-20261129-v2b/rank.svg)](https://make.fun/bounty/news-image-20261129/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261129)
[![reward](https://make.fun/badge/news-image-20261129/akuraposo/news-image-20261129-v2b/reward.svg)](https://make.fun/bounty/news-image-20261129?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261129)

# news-image-20261129-v2b — "Big-hero visual"

A program that sums up Sunday 29 November 2026's world news in one
1024×1024 image, for the make.fun bounty
[news-image-20261129](https://make.fun/bounty/news-image-20261129).

## Concept

A newspaper front page with one big hero visual: the top half is a single
split scene — Madrid at dusk, Spanish flag and ballot box on the left
(Spain's snap election: PP 132, Vox 52, right bloc 184 of 350), a burning
tanker in the Strait of Hormuz at night on the right — with the giant
headline **SPAIN TURNS RIGHT** across it. Below, a dense grid of 42 story
cards, each with a code-drawn pictogram and headline, colour-coded by
region, plus a footer naming all 12 regions.

- **44 dated stories** (2 in the hero + 42 cards), all dated or first
  reported 29 November 2026; claims are labelled as claims
  (e.g. "Iran claims" the Hormuz tanker hits).
- **12 regions**, listed in the footer.
- **12+ drawn scenes**: the two hero scenes plus 29 distinct pictograms
  (ballot box, tanker, dove, drone, factory, flag, gavel, quake, capitol,
  charts, shopping bag, flood, bus, virus, music note, rally, rocket,
  percent, cricket, soccer, plane, oil drop, coin, star, shield, bolt,
  ship).
- Headlines are 35 px at 1024 px wide and stay legible when the image is
  downscaled to 510 px.

## Run it

Python 3.13, standard library only, no network at runtime, deterministic
(two runs produce byte-identical output):

```sh
MAKEFUN_OUTPUT_DIR=out python3 main.py
# writes out/entry.png (1024x1024 PNG, <= 1 MiB)
```

## License

MIT — see [LICENSE](LICENSE).
