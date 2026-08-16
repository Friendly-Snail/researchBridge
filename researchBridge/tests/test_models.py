from datetime import datetime

import pytest
from sqlalchemy.exc import IntegrityError

from app import db
from app.model.models import (
    Application,
    Department,
    Field,
    Language,
    Position,
    Professor,
    Student,
    User,
)


def test_password_is_hashed_and_can_be_verified(make_student):
    """Passwords must never be stored as readable plain text."""

    student = make_student(password="correct horse battery staple")

    assert student.passwordHash != "correct horse battery staple"
    assert student.check_password("correct horse battery staple") is True
    assert student.check_password("wrong password") is False


def test_user_query_loads_joined_table_subclasses(make_student, make_professor):
    """A base User query should preserve each row's concrete user type."""

    student = make_student()
    professor = make_professor()

    loaded_users = {user.id: user for user in User.query.all()}

    assert isinstance(loaded_users[student.id], Student)
    assert isinstance(loaded_users[professor.id], Professor)
    assert loaded_users[student.id].userType == "Student"
    assert loaded_users[professor.id].userType == "Professor"


def test_username_must_be_unique(make_student):
    """The database is the final defense against duplicate usernames."""

    make_student(username="same-name")
    duplicate = Student(username="same-name", email="different@example.com")
    db.session.add(duplicate)

    with pytest.raises(IntegrityError):
        db.session.commit()

    # A failed commit leaves the session unusable until it is rolled back.
    db.session.rollback()


def test_wpi_id_must_be_unique(make_student):
    """Two students cannot own the same WPI ID."""

    make_student(username="first-student", wpiId="123456789")
    duplicate = Student(
        username="second-student",
        email="second@example.com",
        wpiId="123456789",
    )
    db.session.add(duplicate)

    with pytest.raises(IntegrityError):
        db.session.commit()

    db.session.rollback()


def test_student_skills_are_bidirectional(make_student, catalog):
    """Appending skills on a student must update the reverse relationships."""

    student = make_student()
    student.languages.append(catalog["python"])
    student.fields.append(catalog["robotics"])
    db.session.commit()

    assert student.languages.all() == [catalog["python"]]
    assert student.fields.all() == [catalog["robotics"]]
    assert catalog["python"].students.first() == student
    assert catalog["robotics"].students.first() == student


def test_position_requirements_are_bidirectional(
    make_professor, make_position, catalog
):
    """Languages and fields must be reachable from either relationship side."""

    professor = make_professor()
    position = make_position(
        professor,
        languages=[catalog["rust"]],
        fields=[catalog["machine_learning"]],
    )

    assert position.languages.all() == [catalog["rust"]]
    assert position.fields.all() == [catalog["machine_learning"]]
    assert catalog["rust"].positions.first() == position
    assert catalog["machine_learning"].positions.first() == position


@pytest.mark.xfail(
    strict=True,
    reason=(
        "Student.knowsLanguage() and Student.likesField() do not return their "
        "boolean expressions, so the add helpers are not currently idempotent."
    ),
)
def test_student_add_helpers_do_not_create_duplicate_links(make_student, catalog):
    """Calling an add helper twice should leave exactly one association row."""

    student = make_student()

    student.addLanguage(catalog["python"])
    student.addLanguage(catalog["python"])
    student.addField(catalog["robotics"])
    student.addField(catalog["robotics"])
    db.session.commit()

    assert student.knowsLanguage(catalog["python"]) is True
    assert student.likesField(catalog["robotics"]) is True
    assert student.languages.count() == 1
    assert student.fields.count() == 1


@pytest.mark.xfail(
    strict=True,
    reason=(
        "Position.needsLanguage() and Position.hasField() do not return their "
        "boolean expressions, so the add helpers are not currently idempotent."
    ),
)
def test_position_add_helpers_do_not_create_duplicate_links(
    make_professor,
    make_position,
    catalog,
):
    """Position requirement helpers should safely ignore repeated additions."""

    position = make_position(make_professor())

    position.addLanguage(catalog["python"])
    position.addLanguage(catalog["python"])
    position.addField(catalog["machine_learning"])
    position.addField(catalog["machine_learning"])
    db.session.commit()

    assert position.needsLanguage(catalog["python"]) is True
    assert position.hasField(catalog["machine_learning"]) is True
    assert position.languages.count() == 1
    assert position.fields.count() == 1


def test_catalog_helpers_return_every_persisted_item(catalog):
    """The convenience methods should expose all selectable catalog entries."""

    assert {language.name for language in Language.getAllLanguages()} == {
        "Python",
        "Rust",
    }
    assert {field.name for field in Field.getAllFields()} == {
        "Machine Learning",
        "Robotics",
    }


def test_department_professor_and_position_relationships(
    make_department,
    make_professor,
    make_position,
):
    """Verify the main ownership graph used by professor-facing routes."""

    department = make_department(name="Computer Science")
    professor = make_professor(department=department)
    position = make_position(professor, title="Explainable AI")

    assert department.professors.first() == professor
    assert professor.department == department
    assert professor.positions.first() == position
    assert position.professor == professor


def test_application_defaults_and_student_lookup_helpers(
    make_student,
    make_professor,
    make_position,
):
    """New applications start pending and connect a student to a position."""

    student = make_student()
    position = make_position(make_professor())
    application = Application(
        studentId=student.id,
        positionId=position.id,
        recomendingProfName="Dr. Reference",
        recomendingProfEmail="reference@example.com",
        statement="I am interested in this research.",
    )
    db.session.add(application)
    db.session.commit()

    assert application.status == "Pending"
    assert isinstance(application.applyDate, datetime)
    assert application.decisionDate is None
    assert application.student == student
    assert application.position == position
    assert student.hasAppliedTo(position.id) is True
    assert student.applicationTo(position.id) == application
    assert student.hasAppliedTo(position.id + 1000) is False
    assert student.applicationTo(position.id + 1000) is None


def test_model_columns_accept_their_documented_maximum_lengths():
    """Boundary values at the declared column sizes should persist cleanly."""

    department = Department(name="D" * 50)
    language = Language(name="L" * 40)
    field = Field(name="F" * 40)
    position = Position(title="T" * 60, description="X" * 2000)
    db.session.add_all([department, language, field, position])
    db.session.commit()

    assert department.name == "D" * 50
    assert language.name == "L" * 40
    assert field.name == "F" * 40
    assert position.title == "T" * 60
    assert position.description == "X" * 2000
