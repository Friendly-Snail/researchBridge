"""Integration tests for authentication and application routes."""

from urllib.parse import urlparse

import pytest

from app import db
from app.model.models import Application, Position, Professor, Student, User


def assert_redirects_to(response, expected_path):
    """Give redirect assertions one clear, reusable failure message."""

    assert response.status_code == 302
    assert urlparse(response.headers["Location"]).path == expected_path


def student_registration_payload(**overrides):
    """Return valid defaults that individual tests can selectively override."""

    data = {
        "firstName": "Ada",
        "lastName": "Lovelace",
        "email": "ada@example.com",
        "username": "adalovelace",
        "password": "analytical-engine",
        "password2": "analytical-engine",
    }
    data.update(overrides)
    return data


def professor_registration_payload(department_id, **overrides):
    data = {
        "firstName": "Barbara",
        "lastName": "Liskov",
        "department": str(department_id),
        "email": "barbara@example.com",
        "username": "barbaraliskov",
        "password": "substitution",
        "password2": "substitution",
    }
    data.update(overrides)
    return data


# ---------------------------------------------------------------------------
# Public pages, registration, login, logout, and password changes
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("path", "expected_text"),
    [
        ("/login", b"Log In"),
        ("/register-student", b"Register as Student"),
        ("/register-professor", b"Register as Professor"),
    ],
)
def test_public_authentication_pages_load(client, path, expected_text):
    response = client.get(path)

    assert response.status_code == 200
    assert expected_text in response.data


def test_anonymous_index_redirects_to_login(client):
    response = client.get("/")

    assert_redirects_to(response, "/login")


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("get", "/logout"),
        ("get", "/change-password"),
        ("get", "/profile/1"),
        ("get", "/edit-profile"),
        ("get", "/create-position"),
        ("get", "/edit-position/1"),
        ("get", "/apply/1"),
        ("get", "/application/1"),
        ("get", "/position/1"),
        ("get", "/unverified-profs"),
        ("post", "/application-status-update/1"),
    ],
)
def test_login_required_routes_reject_anonymous_users(client, method, path):
    response = getattr(client, method)(path)

    assert response.status_code == 302
    assert urlparse(response.headers["Location"]).path == "/login"


def test_student_registration_creates_a_hashed_student_account(client):
    response = client.post("/register-student", data=student_registration_payload())

    assert_redirects_to(response, "/login")
    student = Student.query.filter_by(username="adalovelace").one()
    assert student.email == "ada@example.com"
    assert student.userType == "Student"
    assert student.passwordHash != "analytical-engine"
    assert student.check_password("analytical-engine") is True


def test_invalid_student_registration_rerenders_without_creating_a_user(client):
    response = client.post(
        "/register-student",
        data=student_registration_payload(
            email="not-an-email",
            password2="does-not-match",
        ),
    )

    assert response.status_code == 200
    assert User.query.count() == 0
    assert b"Invalid email address" in response.data
    assert b"Field must be equal to password" in response.data


def test_duplicate_registration_is_rejected(client, make_student):
    make_student(username="adalovelace", email="ada@example.com")

    response = client.post("/register-student", data=student_registration_payload())

    assert response.status_code == 200
    assert User.query.count() == 1
    assert b"username is already taken" in response.data
    assert b"email is already taken" in response.data


def test_professor_registration_links_department_and_starts_unverified(
    client,
    make_department,
):
    department = make_department(name="Computer Science")

    response = client.post(
        "/register-professor",
        data=professor_registration_payload(department.id),
    )

    assert_redirects_to(response, "/login")
    professor = Professor.query.filter_by(username="barbaraliskov").one()
    assert professor.department == department
    assert professor.isVerified is False
    assert professor.check_password("substitution") is True


def test_valid_student_login_creates_an_authenticated_session(client, make_student):
    student = make_student(username="student-login", password="correct-password")

    response = client.post(
        "/login",
        data={"username": student.username, "password": "correct-password"},
    )

    assert_redirects_to(response, "/index")
    with client.session_transaction() as session:
        assert session["_user_id"] == str(student.id)


def test_invalid_login_shows_a_generic_error(client, make_student):
    make_student(username="known-user", password="correct-password")

    response = client.post(
        "/login",
        data={"username": "known-user", "password": "wrong-password"},
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Invalid username or password" in response.data


def test_unverified_professor_cannot_log_in(client, make_professor):
    professor = make_professor(
        username="waiting-professor",
        password="correct-password",
        is_verified=False,
    )

    response = client.post(
        "/login",
        data={"username": professor.username, "password": "correct-password"},
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"ask your department head to verify" in response.data
    with client.session_transaction() as session:
        assert "_user_id" not in session


def test_authenticated_user_is_redirected_away_from_registration(
    client,
    login,
    make_student,
):
    student = make_student()
    login(student.username, "student-password")

    response = client.get("/register-student")

    assert_redirects_to(response, "/index")


def test_logout_clears_the_session(client, login, make_student):
    student = make_student()
    login(student.username, "student-password")

    response = client.get("/logout")

    assert_redirects_to(response, "/login")
    with client.session_transaction() as session:
        assert "_user_id" not in session


def test_password_change_replaces_the_old_password(client, login, make_student):
    student = make_student(password="old-password")
    login(student.username, "old-password")

    response = client.post(
        "/change-password",
        data={
            "oldPassword": "old-password",
            "newPassword": "new-password",
            "newPassword2": "new-password",
        },
    )

    assert_redirects_to(response, "/index")
    db.session.refresh(student)
    assert student.check_password("old-password") is False
    assert student.check_password("new-password") is True


@pytest.mark.xfail(
    strict=True,
    reason=(
        "The wrong-password branch calls url_for('change-password.html'), which "
        "is not a registered endpoint and raises BuildError."
    ),
)
def test_wrong_old_password_is_rejected_without_changing_password(
    client,
    login,
    make_student,
):
    student = make_student(password="old-password")
    login(student.username, "old-password")

    response = client.post(
        "/change-password",
        data={
            "oldPassword": "wrong-password",
            "newPassword": "new-password",
            "newPassword2": "new-password",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Invalid old password" in response.data
    db.session.refresh(student)
    assert student.check_password("old-password") is True


# ---------------------------------------------------------------------------
# Dashboards and profiles
# ---------------------------------------------------------------------------


def test_student_index_lists_available_positions(
    client,
    login,
    make_student,
    make_professor,
    make_position,
):
    student = make_student()
    position = make_position(make_professor(), title="Human-Robot Interaction")
    login(student.username, "student-password")

    response = client.get("/index")

    assert response.status_code == 200
    assert position.title.encode() in response.data
    assert b"Explore open positions" in response.data


def test_student_can_filter_positions_by_language_and_field(
    client,
    login,
    make_student,
    make_professor,
    make_position,
    catalog,
):
    student = make_student()
    professor = make_professor()
    matching = make_position(
        professor,
        title="Python Robotics",
        languages=[catalog["python"]],
        fields=[catalog["robotics"]],
    )
    nonmatching = make_position(
        professor,
        title="Rust Machine Learning",
        languages=[catalog["rust"]],
        fields=[catalog["machine_learning"]],
    )
    login(student.username, "student-password")

    response = client.post(
        "/index",
        data={
            "languages": [str(catalog["python"].id)],
            "fields": [str(catalog["robotics"].id)],
        },
    )

    assert response.status_code == 200
    assert matching.title.encode() in response.data
    assert nonmatching.title.encode() not in response.data


@pytest.mark.xfail(
    strict=True,
    reason="The professor index currently queries Position.query.all().",
)
def test_professor_index_only_lists_positions_owned_by_current_professor(
    client,
    login,
    make_professor,
    make_position,
):
    current_professor = make_professor(username="current-professor")
    other_professor = make_professor(username="other-professor")
    owned = make_position(current_professor, title="Owned Position")
    # Avoid punctuation that Jinja escapes (for example an apostrophe becoming
    # ``&#39;``), so this assertion measures filtering rather than HTML escaping.
    not_owned = make_position(other_professor, title="Other Professor Position")
    login(current_professor.username, "professor-password")

    response = client.get("/index")

    assert response.status_code == 200
    assert owned.title.encode() in response.data
    assert not_owned.title.encode() not in response.data


def test_student_profile_displays_student_details(client, login, make_student):
    viewer = make_student(username="viewer")
    profile_student = make_student(
        username="profile-student",
        first_name="Profile",
        last_name="Student",
        major="Computer Science",
        gpa=3.8,
    )
    login(viewer.username, "student-password")

    response = client.get(f"/profile/{profile_student.id}")

    assert response.status_code == 200
    assert b"Profile Student" in response.data
    assert b"Computer Science" in response.data
    assert b"3.8" in response.data


def test_missing_profile_redirects_with_an_error(client, login, make_student):
    student = make_student()
    login(student.username, "student-password")

    response = client.get("/profile/99999", follow_redirects=True)

    assert response.status_code == 200
    assert b"Error finding Profile" in response.data


def test_student_can_update_profile_and_skill_selections(
    client,
    login,
    make_student,
    catalog,
):
    student = make_student(first_name="Old", last_name="Name")
    login(student.username, "student-password")

    response = client.post(
        "/edit-profile",
        data={
            "firstName": "New",
            "lastName": "Name",
            "address": "100 Institute Road",
            "wpiId": "123456789",
            "gpa": "3.75",
            "major": "Computer Science",
            "gradDate": "May 2024",
            "languages": [str(catalog["python"].id)],
            "fields": [str(catalog["robotics"].id)],
            "bio": "Interested in responsible robotics.",
        },
    )

    assert_redirects_to(response, f"/profile/{student.id}")
    db.session.refresh(student)
    assert student.firstName == "New"
    assert student.wpiId == "123456789"
    assert student.gpa == pytest.approx(3.75)
    assert student.languages.all() == [catalog["python"]]
    assert student.fields.all() == [catalog["robotics"]]


def test_professor_can_update_profile(client, login, make_professor):
    professor = make_professor(first_name="Old", last_name="Name")
    login(professor.username, "professor-password")

    response = client.post(
        "/edit-profile",
        data={
            "firstName": "New",
            "lastName": "Professor",
            "email": professor.email,
            "username": professor.username,
            "address": "200 Institute Road",
            "title": "Associate Professor",
            "bio": "Researches trustworthy systems.",
        },
    )

    assert_redirects_to(response, f"/profile/{professor.id}")
    db.session.refresh(professor)
    assert professor.firstName == "New"
    assert professor.lastName == "Professor"
    assert professor.title == "Associate Professor"
    assert professor.bio == "Researches trustworthy systems."


# ---------------------------------------------------------------------------
# Position creation, editing, viewing, and applications
# ---------------------------------------------------------------------------


def test_professor_can_create_position_with_requirements(
    client,
    login,
    make_professor,
    catalog,
):
    professor = make_professor()
    login(professor.username, "professor-password")

    response = client.post(
        "/create-position",
        data={
            "title": "Secure Machine Learning",
            "weeklyHours": "12",
            "description": "Study adversarial robustness.",
            "languages": [str(catalog["python"].id)],
            "fields": [str(catalog["machine_learning"].id)],
        },
    )

    position = Position.query.one()
    assert_redirects_to(response, f"/position/{position.id}")
    assert position.professor == professor
    assert position.weeklyHours == 12
    assert position.languages.all() == [catalog["python"]]
    assert position.fields.all() == [catalog["machine_learning"]]


def test_student_cannot_create_a_position(client, login, make_student):
    student = make_student()
    login(student.username, "student-password")

    response = client.post(
        "/create-position",
        data={
            "title": "Unauthorized Position",
            "weeklyHours": "10",
            "description": "This should not be created.",
        },
    )

    assert_redirects_to(response, "/index")
    assert Position.query.count() == 0


def test_position_owner_can_edit_position(
    client,
    login,
    make_professor,
    make_position,
    catalog,
):
    professor = make_professor()
    position = make_position(
        professor,
        title="Old Title",
        languages=[catalog["rust"]],
        fields=[catalog["robotics"]],
    )
    login(professor.username, "professor-password")

    response = client.post(
        f"/edit-position/{position.id}",
        data={
            "title": "New Title",
            "weeklyHours": "15",
            "description": "Updated description.",
            "languages": [str(catalog["python"].id)],
            "fields": [str(catalog["machine_learning"].id)],
        },
    )

    assert_redirects_to(response, "/index")
    db.session.refresh(position)
    assert position.title == "New Title"
    assert position.weeklyHours == 15
    assert position.languages.all() == [catalog["python"]]
    assert position.fields.all() == [catalog["machine_learning"]]


def test_nonowner_cannot_edit_position(
    client,
    login,
    make_professor,
    make_position,
):
    owner = make_professor(username="owner")
    other = make_professor(username="other")
    position = make_position(owner, title="Original Title")
    login(other.username, "professor-password")

    response = client.post(
        f"/edit-position/{position.id}",
        data={
            "title": "Tampered Title",
            "weeklyHours": "1",
            "description": "Unauthorized edit.",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"not a Position you created" in response.data
    db.session.refresh(position)
    assert position.title == "Original Title"


@pytest.mark.xfail(
    strict=True,
    reason="editPosition dereferences oldPosition.professor before checking for None.",
)
def test_editing_missing_position_returns_not_found(client, login, make_professor):
    professor = make_professor()
    login(professor.username, "professor-password")

    response = client.get("/edit-position/99999")

    assert response.status_code == 404


def test_position_page_displays_position(
    client, login, make_student, make_professor, make_position
):
    student = make_student()
    position = make_position(make_professor(), title="Visible Position")
    login(student.username, "student-password")

    response = client.get(f"/position/{position.id}")

    assert response.status_code == 200
    assert b"Visible Position" in response.data


def test_missing_position_page_returns_404(client, login, make_student):
    student = make_student()
    login(student.username, "student-password")

    response = client.get("/position/99999")

    assert response.status_code == 404


def test_student_can_apply_to_position(
    client,
    login,
    make_student,
    make_professor,
    make_position,
):
    student = make_student()
    position = make_position(make_professor())
    login(student.username, "student-password")

    response = client.post(
        f"/apply/{position.id}",
        data={
            "professorName": "Dr. Reference",
            "professorEmail": "reference@example.com",
            "coverLetter": "I would be a strong fit.",
        },
    )

    assert_redirects_to(response, "/index")
    application = Application.query.one()
    assert application.student == student
    assert application.position == position
    assert application.statement == "I would be a strong fit."
    assert application.status == "Pending"


def test_duplicate_application_is_not_created(
    client,
    login,
    make_student,
    make_professor,
    make_position,
    make_application,
):
    student = make_student()
    position = make_position(make_professor())
    make_application(student, position)
    login(student.username, "student-password")

    response = client.post(
        f"/apply/{position.id}",
        data={
            "professorName": "Dr. Reference",
            "professorEmail": "reference@example.com",
            "coverLetter": "A duplicate application.",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"already applied" in response.data
    assert Application.query.count() == 1


def test_applying_to_missing_position_redirects_with_error(client, login, make_student):
    student = make_student()
    login(student.username, "student-password")

    response = client.get("/apply/99999", follow_redirects=True)

    assert response.status_code == 200
    assert b"Error finding position" in response.data
    assert Application.query.count() == 0


@pytest.mark.xfail(
    strict=True,
    reason="The apply route does not currently restrict applications to students.",
)
def test_professor_cannot_submit_application(
    client,
    login,
    make_professor,
    make_position,
):
    applicant = make_professor(username="applicant")
    position = make_position(make_professor(username="position-owner"))
    login(applicant.username, "professor-password")

    response = client.post(
        f"/apply/{position.id}",
        data={
            "professorName": "Dr. Reference",
            "professorEmail": "reference@example.com",
            "coverLetter": "Professors should not apply as students.",
        },
    )

    assert_redirects_to(response, "/index")
    assert Application.query.count() == 0


def test_student_can_view_own_application(
    client,
    login,
    make_student,
    make_professor,
    make_position,
    make_application,
):
    student = make_student()
    position = make_position(make_professor(), title="Applied Position")
    application = make_application(student, position, statement="My statement")
    login(student.username, "student-password")

    response = client.get(f"/application/{application.id}")

    assert response.status_code == 200
    assert b"Applied Position" in response.data
    assert b"My statement" in response.data
    assert b"Pending" in response.data


@pytest.mark.xfail(
    strict=True,
    reason="viewApplication does not check student ownership.",
)
def test_student_cannot_view_another_students_application(
    client,
    login,
    make_student,
    make_professor,
    make_position,
    make_application,
):
    owner = make_student(username="application-owner")
    other = make_student(username="other-student")
    application = make_application(owner, make_position(make_professor()))
    login(other.username, "student-password")

    response = client.get(f"/application/{application.id}")

    assert response.status_code in {403, 404}


@pytest.mark.xfail(
    strict=True,
    reason="viewApplication dereferences a missing application instead of returning 404.",
)
def test_missing_application_returns_not_found(client, login, make_student):
    student = make_student()
    login(student.username, "student-password")

    response = client.get("/application/99999")

    assert response.status_code == 404


def test_position_owner_can_accept_application(
    client,
    login,
    make_student,
    make_professor,
    make_position,
    make_application,
):
    professor = make_professor()
    application = make_application(
        make_student(),
        make_position(professor),
    )
    login(professor.username, "professor-password")

    response = client.post(
        f"/application-status-update/{application.id}",
        data={"changeStatus": "Accepted"},
    )

    assert_redirects_to(response, f"/application/{application.id}")
    db.session.refresh(application)
    assert application.status == "Accepted"
    assert application.decisionDate is not None


def test_student_cannot_change_application_status(
    client,
    login,
    make_student,
    make_professor,
    make_position,
    make_application,
):
    student = make_student()
    application = make_application(student, make_position(make_professor()))
    login(student.username, "student-password")

    response = client.post(
        f"/application-status-update/{application.id}",
        data={"changeStatus": "Accepted"},
    )

    assert_redirects_to(response, "/index")
    db.session.refresh(application)
    assert application.status == "Pending"


@pytest.mark.xfail(
    strict=True,
    reason="applicationStatusUpdate does not verify that the professor owns the position.",
)
def test_unrelated_professor_cannot_change_application_status(
    client,
    login,
    make_student,
    make_professor,
    make_position,
    make_application,
):
    owner = make_professor(username="owner")
    unrelated = make_professor(username="unrelated")
    application = make_application(make_student(), make_position(owner))
    login(unrelated.username, "professor-password")

    response = client.post(
        f"/application-status-update/{application.id}",
        data={"changeStatus": "Accepted"},
    )

    assert response.status_code in {403, 404}
    db.session.refresh(application)
    assert application.status == "Pending"


# ---------------------------------------------------------------------------
# Department-head account approval
# ---------------------------------------------------------------------------


def test_department_head_sees_only_unverified_professors_in_own_department(
    client,
    login,
    make_department,
    make_professor,
):
    own_department = make_department(name="Computer Science")
    other_department = make_department(name="Biology")
    head = make_professor(
        username="department-head",
        department=own_department,
        is_head=True,
    )
    waiting = make_professor(
        username="waiting-own-department",
        first_name="Waiting",
        last_name="Own",
        department=own_department,
        is_verified=False,
    )
    make_professor(
        username="already-verified",
        first_name="Already",
        last_name="Verified",
        department=own_department,
        is_verified=True,
    )
    make_professor(
        username="waiting-other-department",
        first_name="Waiting",
        last_name="Other",
        department=other_department,
        is_verified=False,
    )
    login(head.username, "professor-password")

    response = client.get("/unverified-profs")

    assert response.status_code == 200
    assert waiting.username.encode() in response.data
    assert b"already-verified" not in response.data
    assert b"waiting-other-department" not in response.data


def test_nonhead_cannot_open_unverified_professor_list(client, login, make_professor):
    professor = make_professor(is_head=False)
    login(professor.username, "professor-password")

    response = client.get("/unverified-profs")

    assert_redirects_to(response, "/index")


def test_department_head_can_verify_professor(
    client,
    login,
    make_department,
    make_professor,
):
    department = make_department()
    head = make_professor(username="head", department=department, is_head=True)
    waiting = make_professor(
        username="waiting",
        department=department,
        is_verified=False,
    )
    login(head.username, "professor-password")

    response = client.post(f"/verify-prof/{waiting.id}")

    assert_redirects_to(response, "/unverified-profs")
    db.session.refresh(waiting)
    assert waiting.isVerified is True


def test_department_head_can_remove_unverified_professor(
    client,
    login,
    make_department,
    make_professor,
):
    department = make_department()
    head = make_professor(username="head", department=department, is_head=True)
    waiting = make_professor(
        username="waiting",
        department=department,
        is_verified=False,
    )
    waiting_id = waiting.id
    login(head.username, "professor-password")

    response = client.post(f"/remove-prof/{waiting_id}")

    assert_redirects_to(response, "/unverified-profs")
    assert db.session.get(Professor, waiting_id) is None


def test_verified_professor_is_not_removed(
    client,
    login,
    make_department,
    make_professor,
):
    department = make_department()
    head = make_professor(username="head", department=department, is_head=True)
    verified = make_professor(
        username="verified",
        department=department,
        is_verified=True,
    )
    login(head.username, "professor-password")

    response = client.post(f"/remove-prof/{verified.id}")

    assert_redirects_to(response, "/unverified-profs")
    assert db.session.get(Professor, verified.id) is not None


@pytest.mark.xfail(
    strict=True,
    reason="verifyProfessor does not enforce that both professors share a department.",
)
def test_head_cannot_verify_professor_from_another_department(
    client,
    login,
    make_department,
    make_professor,
):
    head_department = make_department(name="Computer Science")
    other_department = make_department(name="Biology")
    head = make_professor(
        username="head",
        department=head_department,
        is_head=True,
    )
    outside_professor = make_professor(
        username="outside",
        department=other_department,
        is_verified=False,
    )
    login(head.username, "professor-password")

    response = client.post(f"/verify-prof/{outside_professor.id}")

    assert response.status_code in {403, 404}
    db.session.refresh(outside_professor)
    assert outside_professor.isVerified is False


@pytest.mark.parametrize(
    "path",
    [
        "/verify-prof/1",
        "/remove-prof/1",
        "/application-status-update/1",
    ],
)
def test_state_changing_routes_reject_get_requests(client, path):
    """Mutations are POST-only so crawlers or ordinary links cannot trigger them."""

    response = client.get(path)

    assert response.status_code == 405
