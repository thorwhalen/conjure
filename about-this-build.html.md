# About this build

This documentation was built on **2026-12-23 05:14 UTC** from commit 4c61729 on branch main, for **conjure 0.0.1** (from pyproject.toml).

#### NOTE
Nothing suggests a mismatch: the tree was clean at the commit above, and the documented version is the one on PyPI.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 4c617295303be6050c951475c419bee155c330cd |
| Branch              | main                                     |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/thorwhalen/conjure    |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | thorwhalen/conjure                                                            |
| Run          | 51253898250                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | 4c617295303be6050c951475c419bee155c330cd (in the history of the built commit) |

## Tools

|          |         |
|----------|---------|
| epythet  | 0.2.26  |
| Sphinx   | 9.1.1   |
| docutils | 0.22.4  |
| Python   | 3.12.16 |

## Configuration as resolved

|               |                             |
|---------------|-----------------------------|
| theme         | auto (Sphinx theme shibuya) |
| accent        | #006e4b                     |
| api_generator | autosummary                 |
| ignore        | tests/, scrap/, examples/   |
| agent_outputs | true                        |
| aggregates    | md                          |
| ai_artifacts  | true                        |

## Package on PyPI

conjure is not on PyPI.

## Reproduce

```bash
git clone https://github.com/thorwhalen/conjure && cd conjure
git checkout 4c617295303be6050c951475c419bee155c330cd
pip install "epythet==0.2.26"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
