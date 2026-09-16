---
name: ui-test-gen
description: Records and generates Playwright UI automation scripts from a target URL, then injects assertions and converts them into pytest-playwright cases. Use when the user asks to record UI tests, "录一段 Playwright", "UI 自动化", "前端 E2E", or supplies a web URL to be exercised.
---

# ui-test-gen

## What this skill does

Drives `playwright codegen` to record user actions, then refactors the script into a pytest-playwright file with explicit waits, semantic locators, and assertions.

## When to trigger

- User says: "录一段 Playwright" / "录制 UI 用例" / "E2E 测试"
- User provides a URL and wants automated UI verification
- User asks to convert manual steps into Playwright code

## Prerequisites

```
pip install pytest-playwright
playwright install chromium
```

## Workflow

```
- [ ] Step 1: Confirm target URL + browser
- [ ] Step 2: Launch codegen and let user perform actions
- [ ] Step 3: Save raw script to tests/ui/_recorded_<name>.py
- [ ] Step 4: Refactor: replace XPath with semantic locators
- [ ] Step 5: Inject expect() assertions at each milestone
- [ ] Step 6: Wrap into pytest-playwright function with fixtures
- [ ] Step 7: Run with --headed once, then headless
```

## Recording command

```bash
playwright codegen --target python-pytest --output tests/ui/_recorded_login.py https://example.com
```

## Refactor checklist

- Replace `page.click("xpath=...")` with `page.get_by_role(...)` / `get_by_label(...)` / `get_by_test_id(...)`
- Replace `time.sleep` with `expect(...).to_be_visible()` / `to_have_text()`
- Extract base URL into a fixture from `pytest --base-url`
- Group related actions into Page Object methods if file > 80 lines

## Output template

```python
import pytest
from playwright.sync_api import Page, expect


@pytest.mark.e2e
def test_login_flow(page: Page, base_url: str):
    page.goto(base_url)

    page.get_by_label("用户名").fill("alice")
    page.get_by_label("密码").fill("Passw0rd!")
    page.get_by_role("button", name="登录").click()

    expect(page).to_have_url(f"{base_url}/dashboard")
    expect(page.get_by_test_id("user-menu")).to_contain_text("alice")
```

## conftest.py template

```python
import pytest


def pytest_addoption(parser):
    parser.addoption("--base-url", action="store", default="http://localhost:3000")


@pytest.fixture
def base_url(request):
    return request.config.getoption("--base-url")
```

## Rules

- Prefer role / label / test-id locators over CSS / XPath
- One assertion per logical milestone
- Use `page.wait_for_load_state("networkidle")` only as last resort
- Always save trace on failure

## Anti-patterns

- Leaving raw codegen output without refactor
- `time.sleep` in committed tests
- Brittle XPath like `//div[3]/span[2]`
- Hardcoded credentials in scripts
