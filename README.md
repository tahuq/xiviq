# xiviq

Lint-style url to path checks for file paths, implemented in Python with zero dependencies.

Url to path checks for file paths (python, single file, no dependencies)


## Documentation

- [Usage guide](./USAGE.md): commands, flags and exit codes
- [Design notes](./DESIGN.md): scope and the decisions behind the output format
- [FAQ](./FAQ.md): common questions about url to path
- [Changelog](./CHANGELOG.md): what changed in each release
- [Examples](./EXAMPLES.md): sample inputs and the reports they produce
- [Releases](https://github.com/tahuq/xiviq/releases) and [wiki](https://github.com/tahuq/xiviq/wiki)

## The problem

Symlinks can make two different paths point to one file. That alone justifies a check. Add the fact that Unicode file names may be stored in NFC or NFD depending on the OS.

## Quick start

```sh
python -m xiviq sample.path
```

From code:

```python
from main import run

code = run(["--apply", "sample.path"])
raise SystemExit(code)
```

Returns 0 if nothing was found, 1 if any check failed, 2 if the input could not be read.

## Checks

- Case-insensitive file systems make Readme.md and README.md collide.
- Windows accepts both slashes but some APIs only one.
- Reserved names like CON and NUL cannot be files on Windows.

## Setup

```sh
pip install git+https://github.com/tahuq/xiviq
```

Zero dependencies; requires Python 3.10 or newer.

## Command-line options

| Option | Effect |
|---|---|
| `--json` | emit a JSON array of findings |
| `--from-stdin` | take input on standard input |
| `--no-output` | only the exit status matters |
| `--stop` | halt after the first failing check |

## Not supported

Regional variants are recognised but not normalised.

## Reporting issues

Pull requests should add a test that fails before the fix.

## Reference

Symlinks can make two different paths point to one file. Unicode file names may be stored in NFC or NFD depending on the OS. Case-insensitive file systems make Readme.md and README.md collide. Windows accepts both slashes but some APIs only one. Reserved names like CON and NUL cannot be files on Windows. Path length limits differ between systems and APIs.

## Example run

```
[WARN] xiviq path=1 symlinks can make two different paths point to one file
[OK] xiviq path=2 Unicode file names may be stored in NFC or NFD depending on 
[OK] xiviq path=3 case-insensitive file systems make Readme.md and README.md c
[OK] xiviq path=4 Windows accepts both slashes but some APIs only one
[OK] xiviq path=5 reserved names like CON and NUL cannot be files on Windows
[OK] xiviq path=6 path length limits differ between systems and APIs
[OK] xiviq path=7 symlinks can make two different paths point to one file
```

## How it is tested

Tests run every check against small inputs and compare the result with a golden file. Regressions get a new golden file.

## Principles

Everything is a command-line option. Unclear input is flagged rather than interpreted. Fails closed; options open it up.

## Releases

- 0.1.0 published as a GitHub release.
