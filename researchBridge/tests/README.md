# researchBridge test suite

This directory uses `pytest` throughout. The suite is split by responsibility:

- `conftest.py` creates an isolated in-memory database and reusable factories.
- `test_models.py` checks model constraints, relationships, defaults, and helpers.
- `test_forms.py` checks individual WTForms validation rules and boundaries.
- `test_routes.py` checks HTTP responses, authentication, authorization, and
  database side effects.

## Run the tests

From the project directory, install the project's pinned dependencies and run:

```powershell
python -m pip install -r requirements.txt
python -m pytest -q
```

The current application produces **74 passing tests and 12 expected failures**.
An expected failure is marked with `@pytest.mark.xfail(strict=True)`. These tests
describe correct behavior that the application does not implement yet. Pytest
still exits successfully while those known defects remain. After fixing one,
remove its `xfail` marker; strict mode deliberately reports an unexpected pass
so that a resolved defect is not left mislabeled forever.

The expected failures document these current issues:

1. Four model membership helpers calculate booleans but do not return them.
2. Weekly hours and GPA are missing range validation.
3. The wrong-old-password path builds a URL for a nonexistent endpoint.
4. A professor's dashboard queries every position instead of only their own.
5. Some routes dereference missing positions/applications instead of returning
   a controlled 404 response.
6. Application role/ownership checks are incomplete.
7. A department head can verify a professor from another department.

## Optional coverage report

```powershell
python -m pip install coverage
python -m coverage run --branch --source=app -m pytest -q
python -m coverage report -m
```

Against the supplied archive, this suite currently reports **88% branch-aware
application coverage**.