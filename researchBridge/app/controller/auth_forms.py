from flask_wtf import FlaskForm
from wtforms import StringField, SubmitField, PasswordField, TextAreaField, BooleanField, FloatField, SelectField
from wtforms_sqlalchemy.fields import QuerySelectMultipleField, QuerySelectField
from wtforms.fields.numeric import IntegerField
from wtforms.validators import ValidationError, DataRequired, EqualTo, Length, Email
from wtforms.widgets.core import ListWidget, CheckboxInput
from app.model.models import User, Language, Department

from datetime import datetime

class StudentRegistrationForm(FlaskForm):
    firstName = StringField('First Name', validators=[Length(max=40), DataRequired()])
    lastName = StringField('Last Name', validators=[Length(max=40), DataRequired()])
    email = StringField('Email', validators=[Length(max=80), DataRequired(), Email()])
    username = StringField('Username', validators=[Length(min=4, max=64), DataRequired()])
    password = PasswordField('Password', validators=[DataRequired()])
    password2 = PasswordField('Confirm Password', validators=[EqualTo('password'), DataRequired()])
    submit = SubmitField('Register')
    def validate_username(self, username):
        user = User.query.filter_by(username=username.data).first()
        if user is not None:
            raise ValidationError('This username is already taken. Please choose a different username or Log In.')
    def validate_email(self, email):
        user = User.query.filter_by(email=email.data).first()
        if user is not None:
            raise ValidationError('This email is already taken. Please choose a different email.')

class ProfessorRegistrationForm(FlaskForm):
    firstName = StringField('First Name', validators=[Length(max=40), DataRequired()])
    lastName = StringField('Last Name', validators=[Length(max=40), DataRequired()])
    department = QuerySelectField('Department', query_factory=(lambda : Department.query.all()), get_label=(lambda dept:dept.name))
    email = StringField('Email', validators=[Length(max=80), DataRequired(), Email()])
    username = StringField('Username', validators=[Length(min=4, max=64), DataRequired()])
    password = PasswordField('Password', validators=[DataRequired()])
    password2 = PasswordField('Confirm Password', validators=[EqualTo('password'), DataRequired()])
    submit = SubmitField('Register')
    def validate_username(self, username):
        user = User.query.filter_by(username=username.data).first()
        if user is not None:
            raise ValidationError('This username is already taken. Please choose a different username or Log In.')
    def validate_email(self, email):
        user = User.query.filter_by(email=email.data).first()
        if user is not None:
            raise ValidationError('This email is already taken. Please choose a different email.')

class ProfessorEditProfileForm(FlaskForm):
    firstName = StringField('First Name', validators=[Length(max=40), DataRequired()])
    lastName = StringField('Last Name', validators=[Length(max=40), DataRequired()])
    address = TextAreaField('Address', validators=[Length(max=200)])
    title = StringField('Title', validators=[Length(max=40)])
    submit = SubmitField('Save Changes')

class EditPasswordForm(FlaskForm):
    oldPassword = PasswordField('Old Password', validators=[DataRequired()])
    newPassword = PasswordField('New Password', validators=[DataRequired()])
    newPassword2 = PasswordField('Confirm New Password', validators=[EqualTo('newPassword'), DataRequired()])
    submit = SubmitField('Confirm')

class LoginForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired()])
    password = PasswordField('Password', [DataRequired()])
    remember_me = BooleanField('Remember Me')
    submit = SubmitField('Log In')
