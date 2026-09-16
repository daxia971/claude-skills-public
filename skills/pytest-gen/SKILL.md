---
name: pytest-gen
description: Generates pytest test files from Python source code, including fixtures, parametrize, exception assertions, and state-machine boundary cases. Use when the user asks to write pytest, generate unit tests, "给这段代码写 pytest", "生成测试用例", or refers to a `.py` file that needs coverage.
---

# pytest-gen

## What this skill does

Reads a target Python module (class or function), then produces a runnable pytest file under `tests/`, covering happy path, exception path, boundary values, and illegal state transitions.

## When to trigger

- User says: "给这段代码写 pytest" / "生成单元测试" / "补一下测试用例"
- User points to a `.py` file or function and asks for tests
- User wants higher coverage for an existing module

## Workflow

```
- [ ] Step 1: Locate the target source file
- [ ] Step 2: Parse public classes / functions / signatures
- [ ] Step 3: Identify branches, exceptions, state machines
- [ ] Step 4: Generate fixtures + parametrize matrix
- [ ] Step 5: Write tests/test_<module>.py
- [ ] Step 6: Run pytest -v, fix collection errors
- [ ] Step 7: Report: cases count + pass rate
```

**Step 1 — Locate**: Confirm absolute path. If `tests/` does not exist, create it with `__init__.py`.

**Step 2 — Parse**: Read the source file directly. Never invent functions that do not exist.

**Step 3 — Branch table**: For each public method, list normal inputs, invalid inputs (use `pytest.raises`), boundary values (0, -1, max, empty, None), and state-machine legal/illegal transitions.

**Step 4 — Fixtures**: One module-level fixture for the SUT. Use `parametrize` whenever inputs vary in shape only.

**Step 5 — File output**: Path `tests/test_<module_name>.py`. Imports relative to project root.

**Step 6 — Verify**: Run `pytest -v --tb=short`. Fix only collection-time errors yourself.

## Output template

```python
import pytest
from <module> import <Class>


@pytest.fixture
def sut():
    return <Class>(...)


class Test<Class>Happy:
    def test_<method>_normal(self, sut):
        assert sut.<method>(...) == ...


class Test<Class>Exceptions:
    @pytest.mark.parametrize("bad_input", [None, "", -1])
    def test_<method>_raises(self, sut, bad_input):
        with pytest.raises(<ExceptionType>):
            sut.<method>(bad_input)


class Test<Class>StateMachine:
    def test_illegal_transition(self, sut):
        with pytest.raises(AssertionError):
            sut.<illegal_call>()
```

## Rules

- At least 1 `parametrize` per generated file
- At least 1 `pytest.raises` per generated file
- No print debugging; use assertions only
- Never edit the source under test
- Target ≥ 90% line coverage when feasible

## Anti-patterns

- Generating tests for private `_methods` directly
- Hardcoding absolute paths in tests
- Asserting on log strings instead of behavior
- Catching broad `Exception` in `pytest.raises`
