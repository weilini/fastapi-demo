# Test Plan: Task Manager API

## Goal

Show that users can register, log in and manage their tasks, and that nobody can reach data that is not theirs.

## Scope

**In scope:** registration, login, `/me`, the task endpoints, input validation and error responses.

**Out of scope:** the FastAPI and SQLAlchemy libraries, the hosting platform, and browser testing (the API has no user interface). Load testing is planned for later.

## Risks

Each risk is rated by likelihood and impact. The highest ones are tested first.

| Risk | Likelihood | Impact | Priority |
|---|---|---|---|
| Someone reads or changes tasks without permission | High | High | 1 |
| A forged or expired token is accepted | Low | High | 2 |
| Weak or empty credentials are accepted | High | Medium | 2 |
| Invalid task data is stored | High | Medium | 3 |
| Unexpected input causes a server error | Medium | Medium | 3 |

## Expected limits

| Field | Valid values |
|---|---|
| Username | 3 to 50 characters |
| Password | 8 characters or more, up to 72 bytes (the bcrypt limit) |
| Task title | 1 to 200 characters, not only spaces |

## Test design

| Technique | Where it is used |
|---|---|
| Equivalence partitioning | Valid, missing and wrong-type values for each field |
| Boundary value analysis | Lengths at and just past each limit, such as titles of 0, 1, 200 and 201 characters |
| State transition testing | Logged out, logged in, token expired |
| Decision table testing | Who can do what to a task: owner, another user, not logged in |
| Exploratory testing | Unusual input, before writing automated tests |

## Environment

Automated tests use pytest and the FastAPI test client with a separate SQLite database, which is reset before every test. They run in GitHub Actions on every push and pull request to `main`.

## Defects

Defects are recorded as GitHub issues with steps to reproduce, expected and actual results, and severity. Each fix includes a test that fails without it.

## Exit criteria

- All automated tests pass in CI
- Every priority 1 and 2 risk is covered by at least one automated test
- No open defects of critical or high severity
- Remaining defects are listed as open issues
