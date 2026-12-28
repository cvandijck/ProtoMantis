# Coding Standards

How Python code in ProtoMantis is written and reviewed. Agents and people follow it when writing code, and reviews check code against it. Where this file and existing code disagree, this file wins; fix the code.

Ruff enforces formatting, import order and the lint rules in `pyproject.toml`, and ty checks the types (`make pre-commit` runs both). This file covers what they can't check.

## Consistency

Prefer consistency over local convenience. When a choice would make one part behave differently from its peers, take the option that matches the rest of the code, even when that means revisiting an earlier decision, an ADR or an issue's spec. Say what it overturns: in the pull request's "Beyond the issue", in an Unverified decision comment, and in a new or amended ADR when an ADR is involved. An inconsistency kept on purpose needs a stated reason.

## Language

Write US English everywhere: code, comments, docstrings, user-facing text and docs, such as color, behavior, center and gray. Names from outside the project keep their own spelling.

## Running things

- Use the Makefile for common tasks; `make help` lists them.
- Work in the project's virtual environment and manage dependencies with `uv`; keep `uv.lock` up to date.
- Run scripts as modules: `python -m protomantis`.

## Functions and helpers

A function earns its own name when it hides real work behind a simpler interface. Splitting code into many small helpers moves complexity around without reducing it, and makes a reader jump between definitions to follow one idea.

Extract a function when at least one holds:

- It is called from more than one place.
- It has a job you can name and test on its own, such as a parser, a calculation or a validation.
- The caller then reads as a sequence of named steps, each step doing substantial work.

Don't extract, and inline existing ones:

- **Single-use one-liners** that only wrap a call, an attribute or an expression: `_set_status(status)` for `self._status = status`.
- **Pass-throughs** that forward to another object or function with the same arguments: call the target directly.
- **Splits made only to shorten a function.** A 40-line function that reads top to bottom beats five 8-line helpers used once each.

Don't extract a wrapper around a library function only to share its arguments between callers: the library already is the abstraction, and the wrapper couples the callers, so a change for one changes the other. Repeat the call.

Apply the deletion test to any helper: if deleting it and inlining its body makes the caller clearer or no worse, delete it.

Other rules:

- Give every function type hints. Use built-in generics (`list[str]`, `dict[str, int]`) and `X | None`.
- Keep `uv run ty check` free of diagnostics. Fix the project's own typing: check for `None`, correct the annotation, narrow the type. Only a gap in a library's types gets an ignore on its line: the generic `# type: ignore`, not `# ty: ignore[...]`, so the code is not tied to one checker.
- Pass arguments by keyword when a call has more than one argument (`run(input_file=path, output_file=out)`), so a call reads without its signature and survives reordered parameters.
- Put all imports at module top. No imports inside functions, conditional or not.
- Handle edge cases explicitly and don't swallow errors. Let errors propagate as they are: only an error that reaches someone who can't read a traceback, such as a user of the console script, gets reworded. Don't wrap or re-raise an exception, or add a parameter or an exception type, only to word an error in the libraries.

## Naming

Name functions and methods, private helpers included, verb-noun: the verb says what the call does, the noun what it acts on, so the name documents the function. `load_config_from_file(path)`, `build_report(rows)`, `_resolve_key(file)`; not `config_for_file(path)` or `env_text(name)`.

- **Specific verbs.** Pick the verb that says what happens; `do_`, `handle_`, `process_` and `manage_` say nothing. The verb also tells the reader the cost and side effects:

  | Verb | Means |
  | --- | --- |
  | `get_` | Cheap lookup in memory. |
  | `find_` | Search that may come back empty (returns `None`). |
  | `load_`, `read_` | Read from disk, the network or the environment. |
  | `save_`, `write_` | Write to disk or the network. |
  | `build_`, `create_` | Make a new object from parts. |
  | `compute_` | Derive a value with real work. |
  | `update_`, `set_` | Change an existing object in place. |
  | `detect_`, `parse_`, `validate_` | Inspect input; `validate_` raises on bad input. |

- **Specific nouns.** Name the thing acted on (`report_rows`, `config_entry`), not `data`, `value`, `item` or `info`. This holds for variables too.
- **No redundancy.** Leave out what the class or module already says: `catalog.list_entries()`, not `catalog.list_catalog_entries()`. The noun stays when it says *which* part of the object the method acts on (`add_entry`, `remove_entry`).
- **Whole words.** `compute_average`, not `calc_avg`. Keep names short by dropping redundant words, not by abbreviating; established terms (`id`, `url`, `csv`) are fine.
- **Domain terms.** Use the words in `GLOSSARY.md`; don't coin a synonym for a term it defines.
- **Accurate over short.** A name that misleads is worse than a vague one. When a function's behavior changes, rename it in the same change.

These keep their own shapes:

- **Booleans**, including functions that return one, read as a yes/no question: `is_empty`, `has_header`, `is_port_in_use(port)`.
- **Parameters that take a function** are named like a function, verb first: `get_report_title`. When the function answers a yes/no question, add `_func`, so the name doesn't read as the flag itself: `is_included_func`.
- **Copy-or-share flags**: a flag that chooses between copying and sharing data is `copy: bool`, with NumPy's rule: `True` always copies, `False` always shares or raises `ValueError`.
- **Library names**: when a method or term means what it means in a library the project builds on, reuse that library's name, and its behavior with it: readers already know both. A reused name wins over the verb-noun rule.
- **Properties and attributes** are nouns: `report.title`, `config.num_workers`.
- **Serialization** stays on the class, as `to_<format>` and a `from_<format>` classmethod: `entry.to_dict()`, `Config.from_dict(data)`. Other alternative constructors are classmethods too.
- **Conversions to and from another library's types** are free functions, not methods, kept in one adapter module per library and in pairs, each pair with a round-trip test: `table_to_pandas(table)`, `table_from_pandas(frame)`.
- **Copies with selected data**: a method that returns a plain copy with data added, removed or replaced starts with `copy_with_` / `copy_without_`, so nobody expects it to change the object in place.
- **Pytest fixtures** are nouns, because a test receives them as values: `config_file`. Test names state the behavior: `test_missing_arguments_exit_with_usage_error`.

## Docstrings, comments and layout

A docstring says what the name and signature can't. Pick the smallest form that does that:

1. **None** when the name and arguments make the purpose clear. Ruff doesn't require docstrings.
2. **One line** when the name is too limiting. Write it as a sentence in the imperative or as a noun phrase, ending with a period.
3. **A short paragraph** after the summary line when more context is genuinely needed: the why, a non-obvious constraint, the approach of an algorithm.

Never write `Args:` or `Returns:` blocks; parameter names and type hints carry that. Add a `Raises:` block (Google style) only when raising is part of the function's contract for callers.

Put the docstring directly under the `def` or `class` line. Module docstrings are one line saying what the module is for.

Comments explain a non-obvious design choice or workaround, or label a step of a longer body (below), not what the next line does. Delete comments that restate the code, and docstrings that restate the name.

Write a function body for reading, in steps. A body that does several things in turn, such as checking its input, converting it and building the result, keeps the lines of each step together and separates the steps with a blank line. When the steps are not obvious from the code, give each a short comment above it, a few words saying what the step does, so a reader can skim the steps before reading any line. A short body that does one thing needs neither.

## Classes

- Avoid generic dicts for structured data wherever possible: give it a class with declared, typed fields. A dict stays for a real mapping from keys to values of one kind, such as a lookup by name.
- Pick one of three kinds of class:
  - **Ordinary class** when the data must stay valid for the object's whole life: check it in `__init__` and expose it through read-only properties. Also when the constructor's arguments differ from what is stored, or when the class holds large arrays, whose generated `__eq__`, `__repr__` and `asdict` don't fit. Classes that are mostly behavior, such as controllers and engines, are ordinary classes too.
  - **Dataclass** for a plain record of typed fields with no rules beyond their types. A dataclass that holds numpy arrays sets `eq=False`: the generated `__eq__` cannot compare arrays.
  - **Pydantic `BaseModel`** when serialization or validation matters: data read from or written to a file or JSON, or that must be checked when it is created.
- A class models its data and exposes it through attributes and properties. Give it a method only for behavior tied to what it models. A class's own plain-data form counts: `to_dict`/`from_dict` stay methods. Everything else is a function that takes the object: file formats, conversion to other libraries, rendering and convenience workflows.

## Project organization

- Library code lives in `src/protomantis/`, by concern. The module table in `.claude/skills/protomantis/SKILL.md` says what goes where. Put new code in the module that owns its concern rather than in a new file or a `utils` module.
- A helper used by one module stays private in that module (`_name`). Move it to a shared module only once a second module needs it.
- Tests mirror the source tree: code in `src/protomantis/<package>/<module>.py` is tested in `tests/<package>_tests/test_<module>.py`, and subpackages get their own `<subpackage>_tests/` folder.
- Decisions recorded in `docs/adr/` hold until a new ADR replaces them.

## Tests

Tests are pytest tests. The suite stays small enough that each test earns its upkeep.

**What to test where:**

- **Library code**: unit tests. Mistakes there are silent, and the inputs are clear.
- **Code that connects parts**, such as the console script or an app: integration tests through its entry point, with real objects. A stand-in can hide the bug between two parts.
- **The whole program from the outside**: a few tests, each guarding a connection that broke before or would hurt most.

**When to add a test:**

- Name the plausible bug it would catch. Without one, leave the test out.
- Test a behavior once, at the lowest level where it can really break.
- Extend or replace an existing test before adding one, and delete the tests a change makes redundant.
- A bug fix gets one test that fails without the fix.
- Constants, styling and generated markup go untested, unless the markup carries logic.
- File formats, calculations and anything else that could silently give wrong results get more tests, edge cases included: nobody would notice the mistake otherwise.

Existing tests follow these rules when their code changes.

**How to write one:**

- Keep each test independent and focused on one behavior; share setup through fixtures.
- Put shared builders in `tests/utils.py`. When a second test file needs the same setup, move it there rather than copying it, and never import a helper from another test module.
- Build objects through their constructors. Don't make one with `object.__new__` and set its private fields by hand: every field the class gains then has to be copied into each test.
- Test through the public interface; a private helper that needs its own tests should probably be public or in its own module.
- Mark tests that take more than a few seconds `@pytest.mark.slow`: `make test` skips them, `make test-all` and CI on `main` run them.
- Add a test comment or docstring only when the scenario isn't obvious from the test name.
