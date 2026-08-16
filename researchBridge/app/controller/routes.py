from flask import render_template, Blueprint, flash, redirect, url_for, request
from flask_login import current_user, login_required
from app import db
from datetime import datetime, timezone
from app.model.models import User, Position, Application, Professor, Student, Field, Language
from app.controller.forms import StudentEditProfileForm, ProfessorEditProfileForm, PositionForm, EditPositionForm, ChangeApplicationStatusForm, ApplicationForm, FilterForm
from config import Config

routes_blueprint = Blueprint('routes', __name__)
routes_blueprint.template_folder = Config.TEMPLATE_FOLDER

@routes_blueprint.route('/', methods=['GET', 'POST'])
@routes_blueprint.route('/index', methods=['GET', 'POST'])
def index():
    if current_user.is_anonymous:
        flash('Please sign in.')
        return redirect(url_for('auth.login'))
    
    pos = Position.query.all()

    if current_user.userType == 'Professor':
        return render_template('professor-index.html', positions=pos)
    elif current_user.userType == 'Student':
        fform = FilterForm()
        if fform.validate_on_submit():
            pos = Position.query
            if fform.languages.data != []:
                pos = pos.filter(Position.languages.any(Language.id.in_(map((lambda l : l.id), fform.languages.data))))
            if fform.fields. data != []:
                pos = pos.filter(Position.fields.any(Field.id.in_(map((lambda f : f.id), fform.fields.data))))
            pos.all()
        return render_template('student-index.html', positions=pos, form=fform)

@routes_blueprint.route('/profile/<profileId>', methods=['GET'])
@login_required
def profile(profileId):
    userProfile = User.query.filter_by(id=profileId).first()
    if userProfile is None:
        flash('Error finding Profile!')
        return redirect(url_for('routes.index'))
    
    if userProfile.userType == 'Professor':
        userPositions = Position.query.filter_by(professorId=userProfile.id).all()
        return render_template('professor-profile.html', user=userProfile, positions=userPositions)
    elif userProfile.userType == 'Student':
        return render_template('student-profile.html', title='Student Profile', user=userProfile)
    
@routes_blueprint.route('/edit-profile', methods=['GET', 'POST'])
@login_required
def editProfile():
    if current_user.userType == "Student":
        sform = StudentEditProfileForm()
        if sform.validate_on_submit():
            current_user.firstName = sform.firstName.data
            current_user.lastName = sform.lastName.data
            current_user.address = sform.address.data
            current_user.major = sform.major.data
            current_user.gpa = sform.gpa.data
            current_user.wpiId = sform.wpiId.data
            current_user.bio = sform.bio.data
            current_user.gradDate = datetime.strptime(sform.gradDate.data, "%B %Y")

            for lang in current_user.languages:
                current_user.languages.remove(lang)
            for field in current_user.fields:
                current_user.fields.remove(field)

            for lang in sform.languages.data:
                current_user.addLanguage(lang)
            for field in sform.fields.data:
                current_user.addField(field)

            db.session.add(current_user)
            db.session.commit()
            return redirect(url_for('routes.profile', profileId=current_user.id))
        
        sform.firstName.data = current_user.firstName
        sform.lastName.data = current_user.lastName
        sform.address.data = current_user.address
        sform.major.data = current_user.major
        sform.gradDate.data = current_user.gradDate
        sform.gpa.data = current_user.gpa
        sform.wpiId.data = current_user.wpiId 
        sform.languages.data = current_user.languages
        sform.fields.data = current_user.fields
        sform.bio.data = current_user.bio 

        return render_template('student-edit-profile.html', form=sform)
    
    elif current_user.userType == "Professor":
        eform = ProfessorEditProfileForm()
        changedProfile = User.query.filter_by(id=current_user.id).first()

        if eform.validate_on_submit():
            changedProfile.firstName = eform.firstName.data
            changedProfile.lastName = eform.lastName.data
            changedProfile.address = eform.address.data
            changedProfile.title = eform.title.data
            changedProfile.bio = eform.bio.data
            db.session.commit()
            flash('Profile updated successfully!', 'success')
            return redirect(url_for('routes.profile', profileId=current_user.id))

        # Pre-fill the form with professor's current data
        eform.firstName.data = current_user.firstName
        eform.lastName.data = current_user.lastName
        eform.email.data = current_user.email
        eform.username.data = current_user.username
        eform.address.data = current_user.address
        eform.title.data = current_user.title
        eform.bio.data = changedProfile.bio
        return render_template('professor-edit-profile.html', form=eform)
    else:
        flash('Invalid user type')
        return redirect(url_for('routes.index'))

@routes_blueprint.route('/create-position', methods=['GET', 'POST'])
@login_required
def createPosition():
    if current_user.userType == 'Professor':
        pform = PositionForm()

        if pform.validate_on_submit():
            newPos = Position(title = pform.title.data,
                              weeklyHours = pform.weeklyHours.data,
                              professorId = current_user.id,
                              description = pform.description.data)
            for lang in pform.languages.data:
                newPos.languages.append(lang)
            for field in pform.fields.data:
                newPos.fields.append(field)
            
            db.session.add(newPos)
            db.session.commit()
            flash('New position created: '+ pform.title.data)
            return redirect(url_for('routes.position', positionId=newPos.id))

        else:
            return render_template('create-position.html', form=pform)

    else:
        return redirect(url_for('routes.index'))
    
@routes_blueprint.route('/edit-position/<positionId>', methods=['GET', 'POST'])
@login_required
def editPosition(positionId):
    oldPosition = Position.query.filter_by(id=positionId).first()
    if current_user.id == oldPosition.professor.id:
        pform = PositionForm()
        if pform.validate_on_submit():
            oldPosition.title = pform.title.data
            oldPosition.weeklyHours = pform.weeklyHours.data
            oldPosition.professorId = current_user.id
            oldPosition.description = pform.description.data
            for lang in oldPosition.languages:
                oldPosition.languages.remove(lang)
            for field in oldPosition.fields:
                oldPosition.fields.remove(field)
            db.session.add(oldPosition)
            db.session.commit()

            for lang in pform.languages.data:
                oldPosition.addLanguage(lang)
            for field in pform.fields.data:
                oldPosition.addField(field)

            db.session.add(oldPosition)
            db.session.commit()
            flash('position {} updated'.format(oldPosition.title))
            return redirect(url_for('routes.index'))
        else:
            pform.title.data = oldPosition.title
            pform.weeklyHours.data = oldPosition.weeklyHours
            pform.description.data = oldPosition.description
            for lang in oldPosition.languages:
                pform.languages.data.append(lang)
            for lang in oldPosition.fields:
                pform.fields.data.append(lang)
            return render_template('edit-position.html', form=pform)
    else:
        flash('This is not a Position you created')
        return redirect(url_for('routes.index'))

@routes_blueprint.route('/apply/<positionId>', methods=['GET', 'POST'])
@login_required
def apply(positionId):
    form = ApplicationForm()
    position = Position.query.filter_by(id=positionId).first()
    if position is None:
        flash('Error finding position!')
        return redirect(url_for('routes.index'))

    # Pass professor's name and email to the template
    professorName = f"{position.professor.firstName} {position.professor.lastName}"
    professorEmail = position.professor.email

    if form.validate_on_submit():
        redundantApplication = Application.query.filter_by(studentId=current_user.id).filter_by(positionId=positionId).first()
        if redundantApplication is not None:
            flash("You have already applied to this position!")
            return redirect(url_for('routes.index'))

        application = Application(
            studentId=current_user.id,
            positionId=positionId,
            statement=form.coverLetter.data,
            recomendingProfName=form.professorName.data,
            recomendingProfEmail=form.professorEmail.data
        )
        position.applications.append(application)
        db.session.add(application)
        db.session.add(position)
        db.session.commit()
        flash('Your application has been submitted successfully!', 'success')
        return redirect(url_for('routes.index'))
    return render_template('apply.html', title='Apply to Research Position', form=form, positionId=positionId, professorName=professorName, professorEmail=professorEmail)

@routes_blueprint.route('/application/<appId>', methods=['GET','POST'])
@login_required
def viewApplication(appId):
    sform = ChangeApplicationStatusForm()
    application = Application.query.filter_by(id=appId).first()
    sform.changeStatus.data = application.status
    if current_user.userType == 'Professor':
        return render_template('professor-view-application.html', application=application, form=sform)
    # TODO add a proper student view
    return render_template('professor-view-application.html', application=application, form=sform)

@routes_blueprint.route('/position/<int:positionId>', methods=['GET'])
@login_required
def position(positionId):
    sform = ChangeApplicationStatusForm()
    pos = Position.query.get_or_404(positionId)

    if pos is None:
        flash('Error finding Position!')
        return redirect(url_for('routes.index'))

    return render_template('view-position.html', position=pos, form=sform, title='View Position')

@routes_blueprint.route('/application-status-update/<appId>', methods=['POST'])
@login_required
def applicationStatusUpdate(appId):
    if current_user.userType == 'Professor':
        sform = ChangeApplicationStatusForm()
        if sform.validate_on_submit():
            application = Application.query.filter_by(id=appId).first()
            application.status = sform.changeStatus.data
            if sform.changeStatus.data == 'Accepted' or sform.changeStatus.data == 'Rejected':
                application.decisionDate = datetime.now()
            db.session.add(application)
            db.session.commit()
        flash('status updated')
        return redirect(url_for('routes.viewApplication', appId=application.id))
    else:
        return redirect(url_for('routes.index'))