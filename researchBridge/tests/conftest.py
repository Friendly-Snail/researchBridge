"""Shared pytest setup and small data factories for the researchBridge tests uwu"""

from itertools import count

import pytest

from app import create_app, db
from app.model.models import (
    Application,
    Department,
    Field,
    Language,
    Position,
    Professor,
    Student,
)
from config import Config


class TestConfig(Config):
    """Configuration used only while pytest is running.

    ``sqlite://`` creates a fast in-memory database. Disabling CSRF is normal
    in route tests because these tests focus on application behavior rather
    than Flask-WTF's already-tested token implementation.
    """

    TESTING = True
    SECRET_KEY = "test-only-secret-key"
    SQLALCHEMY_DATABASE_URI = "sqlite://"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    WTF_CSRF_ENABLED = False


@pytest.fixture(scope="session")
def app():
    """Create one Flask application for the entire test session."""

    flask_app = create_app(TestConfig)
    yield flask_app


@pytest.fixture(autouse=True)
def clean_database(app):
    """Give every test a newly created, empty database.

    The fixture is ``autouse`` so forgetting to request it cannot make tests
    share state accidentally. Removing the scoped session before dropping the
    tables also prevents cached ORM objects from leaking into the next test.
    """

    with app.app_context():
        db.create_all()
        yield
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    """Return Flask's in-process HTTP client."""

    return app.test_client()


@pytest.fixture
def make_department():
    """Return a factory that persists departments with unique default names."""

    sequence = count(1)

    def factory(name=None, *, head_id=None):
        number = next(sequence)
        department = Department(
            name=name or f"Department {number}",
            headId=head_id,
        )
        db.session.add(department)
        db.session.commit()
        return department

    return factory


@pytest.fixture
def make_student():
    """Return a factory for valid students with known login credentials."""

    sequence = count(1)

    def factory(
        username=None,
        *,
        password="student-password",
        email=None,
        first_name="Test",
        last_name="Student",
        **overrides,
    ):
        number = next(sequence)
        username = username or f"student{number}"
        student = Student(
            username=username,
            email=email or f"{username}@example.com",
            firstName=first_name,
            lastName=last_name,
            **overrides,
        )
        student.set_password(password)
        db.session.add(student)
        db.session.commit()
        return student

    return factory


@pytest.fixture
def make_professor(make_department):
    """Return a factory for professors.

    Professors are verified by default so most tests can log them in. A test
    that covers account approval can pass ``is_verified=False`` explicitly.
    """

    sequence = count(1)

    def factory(
        username=None,
        *,
        password="professor-password",
        email=None,
        first_name="Test",
        last_name="Professor",
        department=None,
        is_verified=True,
        is_head=False,
        **overrides,
    ):
        number = next(sequence)
        username = username or f"professor{number}"
        department = department or make_department()
        professor = Professor(
            username=username,
            email=email or f"{username}@example.com",
            firstName=first_name,
            lastName=last_name,
            departmentId=department.id,
            isVerified=is_verified,
            isHead=is_head,
            **overrides,
        )
        professor.set_password(password)
        db.session.add(professor)
        db.session.commit()
        return professor

    return factory


@pytest.fixture
def catalog():
    """Create a small set of selectable languages and research fields."""

    python = Language(name="Python")
    rust = Language(name="Rust")
    machine_learning = Field(name="Machine Learning")
    robotics = Field(name="Robotics")
    db.session.add_all([python, rust, machine_learning, robotics])
    db.session.commit()
    return {
        "python": python,
        "rust": rust,
        "machine_learning": machine_learning,
        "robotics": robotics,
    }


@pytest.fixture
def make_position():
    """Return a factory for positions, including optional requirements."""

    sequence = count(1)

    def factory(
        professor,
        title=None,
        *,
        weekly_hours=10,
        description="A research position used by the automated tests.",
        languages=(),
        fields=(),
    ):
        number = next(sequence)
        position = Position(
            title=title or f"Research Position {number}",
            weeklyHours=weekly_hours,
            description=description,
            professorId=professor.id,
        )
        position.languages.extend(languages)
        position.fields.extend(fields)
        db.session.add(position)
        db.session.commit()
        return position

    return factory


@pytest.fixture
def make_application():
    """Return a factory for persisted applications."""

    def factory(
        student,
        position,
        *,
        statement="Please consider my application.",
        professor_name="Dr. Reference",
        professor_email="reference@example.com",
        status="Pending",
    ):
        application = Application(
            studentId=student.id,
            positionId=position.id,
            statement=statement,
            recomendingProfName=professor_name,
            recomendingProfEmail=professor_email,
            status=status,
        )
        db.session.add(application)
        db.session.commit()
        return application

    return factory


@pytest.fixture
def login(client):
    """Return a helper that signs a user in through the real login route."""

    def submit(username, password, *, follow_redirects=False):
        return client.post(
            "/login",
            data={
                "username": username,
                "password": password,
                "remember_me": False,
            },
            follow_redirects=follow_redirects,
        )

    return submit
