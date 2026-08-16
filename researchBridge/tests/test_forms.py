import pytest
from werkzeug.datastructures import MultiDict

from app.controller.auth_forms import (
    EditPasswordForm,
    ProfessorRegistrationForm,
    StudentRegistrationForm,
)
from app.controller.forms import (
    ApplicationForm,
    ChangeApplicationStatusForm,
    PositionForm,
    ProfessorEditProfileForm,
    StudentEditProfileForm,
)


def build_form(app, form_class, data):
    """Construct and validate a form inside the request context WTForms needs."""

    with app.test_request_context(method="POST", data=MultiDict(data)):
        form = form_class()
        is_valid = form.validate()
        # The context closes after this block, but form data/errors remain safe
        # to inspect because validation has already finished.
        return form, is_valid


def test_student_registration_form_accepts_valid_data(app):
    form, is_valid = build_form(
        app,
        StudentRegistrationForm,
        {
            "firstName": "Ada",
            "lastName": "Lovelace",
            "email": "ada@example.com",
            "username": "adalovelace",
            "password": "analytical-engine",
            "password2": "analytical-engine",
        },
    )

    assert is_valid is True
    assert form.errors == {}


@pytest.mark.parametrize(
    ("field_name", "bad_value"),
    [
        ("username", "abc"),  # Registration requires at least four characters.
        ("email", "not-an-email"),
        ("firstName", "A" * 41),
        ("lastName", "L" * 41),
    ],
)
def test_student_registration_form_rejects_invalid_boundaries(
    app,
    field_name,
    bad_value,
):
    data = {
        "firstName": "Grace",
        "lastName": "Hopper",
        "email": "grace@example.com",
        "username": "gracehopper",
        "password": "compiler",
        "password2": "compiler",
    }
    data[field_name] = bad_value

    form, is_valid = build_form(app, StudentRegistrationForm, data)

    assert is_valid is False
    assert field_name in form.errors


def test_registration_form_rejects_mismatched_passwords(app):
    form, is_valid = build_form(
        app,
        StudentRegistrationForm,
        {
            "firstName": "Grace",
            "lastName": "Hopper",
            "email": "grace@example.com",
            "username": "gracehopper",
            "password": "compiler",
            "password2": "different",
        },
    )

    assert is_valid is False
    assert "password2" in form.errors


def test_registration_form_rejects_existing_username_and_email(app, make_student):
    make_student(username="existing", email="existing@example.com")

    form, is_valid = build_form(
        app,
        StudentRegistrationForm,
        {
            "firstName": "New",
            "lastName": "Student",
            "email": "existing@example.com",
            "username": "existing",
            "password": "password",
            "password2": "password",
        },
    )

    assert is_valid is False
    assert "username" in form.errors
    assert "email" in form.errors


def test_professor_registration_form_resolves_a_department(app, make_department):
    department = make_department(name="Computer Science")

    form, is_valid = build_form(
        app,
        ProfessorRegistrationForm,
        {
            "firstName": "Barbara",
            "lastName": "Liskov",
            "department": str(department.id),
            "email": "barbara@example.com",
            "username": "barbaraliskov",
            "password": "substitution",
            "password2": "substitution",
        },
    )

    assert is_valid is True
    assert form.department.data == department


def test_edit_password_form_requires_matching_new_passwords(app):
    form, is_valid = build_form(
        app,
        EditPasswordForm,
        {
            "oldPassword": "old-password",
            "newPassword": "new-password",
            "newPassword2": "does-not-match",
        },
    )

    assert is_valid is False
    assert "newPassword2" in form.errors


def test_application_form_rejects_blank_statement_and_bad_email(app):
    form, is_valid = build_form(
        app,
        ApplicationForm,
        {
            "professorName": "Dr. Reference",
            "professorEmail": "invalid-email",
            "coverLetter": "",
        },
    )

    assert is_valid is False
    assert "professorEmail" in form.errors
    assert "coverLetter" in form.errors


def test_position_form_requires_core_fields(app):
    form, is_valid = build_form(
        app,
        PositionForm,
        {
            "title": "",
            "weeklyHours": "",
            "description": "",
        },
    )

    assert is_valid is False
    assert {"title", "weeklyHours", "description"} <= set(form.errors)


@pytest.mark.xfail(
    strict=True,
    reason="PositionForm.weeklyHours has no NumberRange validator.",
)
def test_position_form_rejects_impossible_weekly_hours(app):
    """Weekly hours should stay within the 1-168 hours in a week boundary."""

    form, is_valid = build_form(
        app,
        PositionForm,
        {
            "title": "Valid title",
            "weeklyHours": "-1",
            "description": "Valid description",
        },
    )

    assert is_valid is False
    assert "weeklyHours" in form.errors


@pytest.mark.xfail(
    strict=True,
    reason="StudentEditProfileForm.gpa has no NumberRange validator.",
)
def test_student_profile_form_rejects_gpa_above_four(app):
    form, is_valid = build_form(
        app,
        StudentEditProfileForm,
        {
            "firstName": "Student",
            "lastName": "Example",
            "wpiId": "123456789",
            "major": "Computer Science",
            "gradDate": "May 2024",
            "gpa": "4.5",
        },
    )

    assert is_valid is False
    assert "gpa" in form.errors


def test_professor_profile_form_rejects_invalid_email(app):
    form, is_valid = build_form(
        app,
        ProfessorEditProfileForm,
        {
            "firstName": "Professor",
            "lastName": "Example",
            "email": "invalid-email",
            "username": "professor",
        },
    )

    assert is_valid is False
    assert "email" in form.errors


def test_status_form_rejects_values_outside_the_declared_choices(app):
    form, is_valid = build_form(
        app,
        ChangeApplicationStatusForm,
        {"changeStatus": "Unknown"},
    )

    assert is_valid is False
    assert "changeStatus" in form.errors
