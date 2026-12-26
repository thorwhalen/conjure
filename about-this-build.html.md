# About this build

This documentation was built on **2026-12-26 12:34 UTC** from commit 52f564c on branch main, for **expertsmith 0.0.1** (from pyproject.toml).

#### WARNING
The documentation and the package may be misaligned:

- The documented version (0.0.1) is behind the latest release on PyPI (0.0.2): `pip install expertsmith` gives newer code than these docs describe.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 52f564c5371018a8ee9a0c149ea93a4fbc38f4a5 |
| Branch              | main                                     |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/thorwhalen/conjure    |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | thorwhalen/conjure                                                            |
| Run          | 51948206085                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | 52f564c5371018a8ee9a0c149ea93a4fbc38f4a5 (in the history of the built commit) |

## Tools

|          |         |
|----------|---------|
| epythet  | 0.2.32  |
| Sphinx   | 9.1.1   |
| docutils | 0.22.4  |
| Python   | 3.12.16 |

## Configuration as resolved

|               |                                         |
|---------------|-----------------------------------------|
| theme         | auto (Sphinx theme sphinxawesome_theme) |
| accent        | #55499c                                 |
| api_generator | autosummary                             |
| ignore        | tests/, scrap/, examples/               |
| agent_outputs | true                                    |
| aggregates    | md                                      |
| ai_artifacts  | true                                    |

## Package on PyPI

Latest release: 0.0.2, newer than the documented version (0.0.1).

## Reproduce

```bash
git clone https://github.com/thorwhalen/conjure && cd conjure
git checkout 52f564c5371018a8ee9a0c149ea93a4fbc38f4a5
pip install "epythet==0.2.32"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
