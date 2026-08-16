from flask_wtf import FlaskForm
from wtforms import StringField, SubmitField, PasswordField, TextAreaField, BooleanField, FloatField, SelectField, FileField
from wtforms_sqlalchemy.fields import QuerySelectMultipleField, QuerySelectField
from wtforms.fields.numeric import IntegerField
from wtforms.validators import ValidationError, DataRequired, EqualTo, Length, Email, NumberRange
from wtforms.widgets.core import ListWidget, CheckboxInput
from app.model.models import User, Language, Field
from flask_login import current_user
from datetime import datetime

class StudentEditProfileForm(FlaskForm):
    firstName = StringField('First Name', validators=[Length(max=40)])
    lastName = StringField('Last Name', validators=[Length(max=40)])
    address = TextAreaField('Address', validators=[Length(max=200)])
    wpiId = StringField('WPI ID Number', validators=[Length(max=20)])
    gpa = FloatField('GPA', validators=[])
    major = SelectField('Major', choices=[('Computer Science', 'Computer Science'), 
                                          ('Electrical and Computer Engineering', 'Electrical and Computer Engineering')])
    gradDate = SelectField('Graduation Date',
                           choices=[('May 2024', 'May 2024'),
                                    ('December 2024', 'December 2024')])
    languages = QuerySelectMultipleField('Languages Known:',
                                         query_factory=(lambda : Language.query.all()),
                                         get_label=(lambda lang : lang.name),
                                         widget=ListWidget(prefix_label=False),
                                         option_widget=CheckboxInput())
    fields = QuerySelectMultipleField('Fields of Intrest:',
                                         query_factory=(lambda : Field.query.all()),
                                         get_label=(lambda field : field.name),
                                         widget=ListWidget(prefix_label=False),
                                         option_widget=CheckboxInput())
    bio = TextAreaField('Bio', validators=[Length(max=2000)])
    submit = SubmitField('Confirm')

class ProfessorEditProfileForm(FlaskForm):
    firstName = StringField('First Name', validators=[Length(max=40), DataRequired()])
    lastName = StringField('Last Name', validators=[Length(max=40), DataRequired()])
    email = StringField('Email', validators=[Length(max=80), DataRequired(), Email()])
    username = StringField('Username', validators=[Length(min=4, max=64), DataRequired()])
    address = TextAreaField('Address', validators=[Length(max=200)])
    title = StringField('Title', validators=[Length(max=40)])
    bio = TextAreaField('Bio', validators=[Length(max=2000)])
    submit = SubmitField('Save Changes')

class EditPositionForm(FlaskForm):
    title = StringField('Title', validators=[DataRequired(), Length(max=60)])
    weeklyHours = IntegerField('Weekly Hours', validators=[DataRequired(), NumberRange(min=1, max=168)])
    description = TextAreaField('Description', validators=[DataRequired(), Length(min=1,max=2000)])
    languages = QuerySelectMultipleField('Edit Languages',
                                            query_factory=(lambda : Language.query.all()),
                                            get_label=(lambda lang : lang.name),
                                            widget=ListWidget(prefix_label=False),
                                            option_widget=CheckboxInput())
    fields = QuerySelectMultipleField('Edit Fields',
                                        query_factory=(lambda : Field.query.all()),
                                        get_label=(lambda field : field.name),
                                        widget=ListWidget(prefix_label=False),
                                        option_widget=CheckboxInput())
    submit = SubmitField('Submit')

class ApplicationForm(FlaskForm):
    professorName = StringField('Recomending Professor Name', validators=[DataRequired(), Length(max=80)])
    professorEmail = StringField('Recomending Professor Email', validators=[DataRequired(), Email()])
    coverLetter = TextAreaField('Cover Letter', validators=[DataRequired()])
    submit = SubmitField('Submit Application')

class ChangeApplicationStatusForm(FlaskForm):
    changeStatus = SelectField('Status', choices=['Pending', 'Accepted', 'Rejected', 'Interview'])
    submit = SubmitField('Save')

class PositionForm(FlaskForm):
    title = StringField('Title', validators=[Length(min=1, max=60)])
    weeklyHours = IntegerField('Weekly Hours', validators=[DataRequired()])
    description = TextAreaField('Description', validators=[DataRequired(), Length(min=1,max=2000)])
    languages = QuerySelectMultipleField('Languages Required',
                                         query_factory=(lambda : Language.query.all()),
                                         get_label=(lambda lang : lang.name),
                                         widget=ListWidget(prefix_label=False),
                                         option_widget=CheckboxInput())
    fields = QuerySelectMultipleField('Fields',
                                         query_factory=(lambda : Field.query.all()),
                                         get_label=(lambda field : field.name),
                                         widget=ListWidget(prefix_label=False),
                                         option_widget=CheckboxInput())
    submit = SubmitField('Post Position')

class FilterForm(FlaskForm):
    fields = QuerySelectMultipleField('Fields: ',
                                         query_factory=(lambda : Field.query.all()),
                                         get_label=(lambda field : field.name),
                                         widget=ListWidget(prefix_label=False),
                                         option_widget=CheckboxInput())
    languages = QuerySelectMultipleField('Languages: ',
                                         query_factory=(lambda : Language.query.all()),
                                         get_label=(lambda lang : lang.name),
                                         widget=ListWidget(prefix_label=False),
                                         option_widget=CheckboxInput())
    submit = SubmitField('Filter')
    