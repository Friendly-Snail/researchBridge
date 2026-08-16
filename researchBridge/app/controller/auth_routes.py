from flask import render_template, redirect, url_for, Blueprint, flash, request
from app import db
from app.controller.auth_forms import StudentRegistrationForm, EditPasswordForm, LoginForm, ProfessorRegistrationForm
from app.model.models import User, Student, Professor
from flask_login import login_user, logout_user, login_required, current_user
from config import Config

auth_blueprint = Blueprint('auth', __name__)
auth_blueprint.template_folder = Config.TEMPLATE_FOLDER

@auth_blueprint.route('/register-student', methods=['GET', 'POST'])
def registerStudent():
    if current_user.is_authenticated:
        return redirect(url_for('routes.index'))

    form = StudentRegistrationForm()
    if form.validate_on_submit():
        newStudent = Student(firstName=form.firstName.data,
                             lastName=form.lastName.data,
                             username=form.username.data,
                             email=form.email.data)
        newStudent.set_password(form.password.data)
        db.session.add(newStudent)
        db.session.commit()
        return redirect(url_for('auth.login'))
    return render_template("register-student.html", form=form)

@auth_blueprint.route('/register-professor', methods=['GET', 'POST'])
def registerProfessor():
    if current_user.is_authenticated:
        return redirect(url_for('routes.index'))

    form = ProfessorRegistrationForm()
    if form.validate_on_submit():
        newProfessor = Professor(firstName=form.firstName.data,
                                 lastName=form.lastName.data,
                                 username=form.username.data,
                                 email=form.email.data,
                                 departmentId=form.department.data.id)
        newProfessor.set_password(form.password.data)
        db.session.add(newProfessor)
        db.session.commit()
        return redirect(url_for('auth.login'))
    return render_template("register-professor.html", form=form)

@auth_blueprint.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('routes.index'))

    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user is None or not user.check_password(form.password.data):
            flash('Invalid username or password')
            return redirect(url_for('auth.login'))
        elif user.userType=='Professor' and not user.isVerified:
            flash('Please ask your department head to verify your account.')
            return redirect(url_for('auth.login'))
        else:
            login_user(user, remember=form.remember_me.data)
            return redirect(url_for('routes.index'))
    return render_template("login.html", form=form)

@auth_blueprint.route('/logout', methods=['GET', 'POST'])
@login_required
def logout():
    logout_user()
    return redirect(url_for('auth.login'))

@auth_blueprint.route('/change-password', methods=['GET', 'POST'])
@login_required
def changePassword():
    form = EditPasswordForm()
    if form.validate_on_submit():
        if not current_user.check_password(form.oldPassword.data):
            flash('Invalid old password')
            return redirect(url_for('change-password.html', form=form))
        #else
        current_user.set_password(form.newPassword.data)
        db.session.commit()
        flash('Password Updated')
        return redirect(url_for('routes.index')) #todo should probably take you to profile

    return render_template("change-password.html", form=form)

@auth_blueprint.route('/unverified-profs', methods=['GET'])
@login_required
def unverifiedProfs():
    if current_user.userType == 'Professor' and current_user.isHead:
        profs = Professor.query.filter_by(isVerified=False).filter_by(departmentId=current_user.departmentId).all()
        return render_template('unverified-profs.html', professors=profs)
    return redirect(url_for('routes.index'))

@auth_blueprint.route('/verify-prof/<professorId>', methods=['POST'])
@login_required
def verifyProfessor(professorId):
    if current_user.userType == 'Professor' and current_user.isHead:
        prof = Professor.query.filter_by(id=professorId).first()
        if prof is not None:
            prof.isVerified = True
            db.session.add(prof)
            db.session.commit()
            flash("prof {} verified".format(prof.lastName))
        else:
            flash("this professor id does not exist")
        return redirect(url_for('auth.unverifiedProfs'))
    return redirect(url_for('routes.index'))


@auth_blueprint.route('/remove-prof/<professorId>', methods=['POST'])
@login_required
def removeProfessor(professorId):
    if current_user.userType == 'Professor' and current_user.isHead:
        prof = Professor.query.filter_by(id=professorId).first()
        if prof is not None and not prof.isVerified:
            db.session.delete(prof)
            db.session.commit()
            flash("removed prof "+prof.lastName)
        else:
            flash("this professor id does not exist")
        return redirect(url_for('auth.unverifiedProfs'))
    return redirect(url_for('routes.index'))