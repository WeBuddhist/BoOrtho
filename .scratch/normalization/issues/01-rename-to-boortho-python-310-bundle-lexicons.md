# 01: Rename to `boortho`, move to Python 3.10, bundle the lexicons

**What to build:** BoOrtho installs and imports as `boortho` on Python 3.10, and the three prepared lexicons ship inside the package. This is the setup work every later ticket builds on. Afterwards an installed package can load the abbreviation, archaic and variant-spelling lexicons as package resources, and the maintainer's build script writes its lexicons straight into the package.

See the spec, **Implementation Decisions → Package** and **→ Lexicons**.

**Blocked by:** None (can start immediately)

**Status:** resolved

- [x] The template package `project_name` is renamed to `boortho`: distribution name, import name, and the coverage target in CI. The template's example module and its placeholder test are removed.
- [x] All four Python pins move to 3.10: the minimum Python in the package metadata (3.10 or later), the Python version CI tests on, mypy's target, and pyupgrade's target in pre-commit.
- [x] The package has no runtime dependencies. PyYAML, which only the build script needs, is a dev dependency.
- [x] The three prepared lexicons move from the repo's data folder into the package as package data, with their contents unchanged.
- [x] The build script writes its three lexicons to the new location. Its source lists and the undecided and unmapped lists stay where they are.
- [x] A test confirms that each of the three bundled lexicons can be read from the installed package. It reads them as raw files; parsing comes in ticket 02.
- [x] CI passes on Python 3.10.

## Comments

Resolved on the `normalization` integration branch in d6a6ab4. Code-review fixes for tickets 01–06 landed in f970dad.
