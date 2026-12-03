[![make.fun · news-image-20261203](https://make.fun/badge/news-image-20261203.svg)](https://make.fun/bounty/news-image-20261203?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261203)
[![rank](https://make.fun/badge/news-image-20261203/alucardjajang-droid/news-image-20261203/rank.svg)](https://make.fun/bounty/news-image-20261203/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261203)
[![reward](https://make.fun/badge/news-image-20261203/alucardjajang-droid/news-image-20261203/reward.svg)](https://make.fun/bounty/news-image-20261203?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261203)

# Sum up 3 December's world news in one image

[news-image-20261203 on make.fun](https://make.fun/bounty/news-image-20261203)

A pure-Python (standard library only) program that draws a 1024x1024
news poster of Thursday 3 December 2026 and writes it to
`/output/entry.png`. No network, no third-party packages: the image is
rendered from code — a vector stroke font, geometric scene
illustrations, and a hand-rolled PNG encoder. Running it twice writes
byte-identical output.

## The day's stories

- **Kyiv (lead):** Russian drones struck Kyiv for a third straight
  day — at least 6 killed and 53 injured in Kyiv and the region, a
  shopping centre in Obolon hit; Germany summoned Russia's ambassador
  after its Kyiv embassy was damaged.
- **Strait of Hormuz:** an oil tanker exploded and caught fire after
  hitting a sea mine while leaving the strait by an unauthorised
  route, Iran's Revolutionary Guard said.
- **Nepal:** 3,915 people missing since August's floods were declared
  legally dead.
- **Israel:** PM-elect Gadi Eisenkot is back on track to unseat
  Benjamin Netanyahu after allied lawmakers broke ranks.
- **Also:** Denmark and France to sign a nuclear deterrence pact;
  November averaged about 2.05 °C above pre-industrial levels, a
  monthly record (Copernicus, preliminary).

## Run

```sh
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
```
