from app import db
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from app import login

@login.user_loader
def load_user(id):
    return User.query.get(int(id))

studentLanguage = db.Table(
    'studentLanguage',
    db.Column('studentId', db.Integer, db.ForeignKey('student.id'), primary_key=True),
    db.Column('languageId', db.Integer, db.ForeignKey('language.id'), primary_key=True)
)
studentField = db.Table(
    'studentField',
    db.Column('studentId', db.Integer, db.ForeignKey('student.id'), primary_key=True),
    db.Column('fieldId', db.Integer, db.ForeignKey('field.id'), primary_key=True)
)
positionLanguage = db.Table(
    'positionLanguage',
    db.Column('positionId', db.Integer, db.ForeignKey('position.id'), primary_key=True),
    db.Column('languageId', db.Integer, db.ForeignKey('language.id'), primary_key=True)
)
positionField = db.Table(
    'positionField',
    db.Column('positionId', db.Integer, db.ForeignKey('position.id'), primary_key=True),
    db.Column('fieldId', db.Integer, db.ForeignKey('field.id'), primary_key=True)
)

class User(db.Model, UserMixin):
    __tablename__ = 'user'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), index=True, unique=True)
    passwordHash = db.Column(db.String(128))
    firstName = db.Column(db.String(40))
    lastName = db.Column(db.String(40))
    email = db.Column(db.String(80))
    address = db.Column(db.String(200))
    bio = db.Column(db.String(2000))
    userType = db.Column(db.String(50))

    __mapper_args__ = {
        'polymorphic_identity': 'User',
        'polymorphic_on' : userType
    }

    def set_password(self, password):
        self.passwordHash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.passwordHash, password)
    
class Student(User):
    __tablename__='student'
    id = db.Column(db.ForeignKey('user.id'), primary_key=True)
    wpiId = db.Column(db.String(20), unique=True)
    gpa = db.Column(db.Float())
    major = db.Column(db.String(40))
    gradDate = db.Column(db.DateTime())
    languages = db.relationship(
        'Language',
        secondary=studentLanguage,
        primaryjoin=(studentLanguage.c.studentId == id),
        lazy='dynamic',
        overlaps='students'
    )
    fields = db.relationship(
        'Field',
        secondary=studentField,
        primaryjoin=(studentField.c.studentId == id),
        lazy='dynamic',
        overlaps='students'
    )
    applications = db.relationship('Application', backref='student', lazy='dynamic')

    __mapper_args__={
        'polymorphic_identity': 'Student'
    }

    def addLanguage(self, lang):
        if not self.knowsLanguage(lang):
            self.languages.append(lang)
        
    def addField(self, field):
        if not self.likesField(field):
            self.fields.append(field)

    def knowsLanguage(self, lang):
        self.languages.filter_by(id=lang.id).count() > 0

    def likesField(self, field):
        self.fields.filter_by(id=field.id).count() > 0

    def hasAppliedTo(self, positionId):
        app = self.applications.filter_by(positionId=positionId).first()
        return app is not None

    def applicationTo(self, positionId):
        app = self.applications.filter_by(positionId=positionId).first()
        return app

class Professor(User):
    __tablename__='professor'
    id = db.Column(db.ForeignKey('user.id'), primary_key=True)
    title = db.Column(db.String(40))
    positions = db.relationship('Position', backref='professor', lazy='dynamic')
    departmentId = db.Column(db.Integer, db.ForeignKey('department.id'))
    isHead = db.Column(db.Boolean, default=False)
    isVerified = db.Column(db.Boolean, default=False)

    __mapper_args__={
        'polymorphic_identity': 'Professor'
    }

class Language(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(40))
    students = db.relationship(
        'Student',
        secondary=studentLanguage,
        primaryjoin=(studentLanguage.c.languageId == id),
        lazy='dynamic',
        overlaps='languages'
    )
    positions = db.relationship(
        'Position',
        secondary=positionLanguage,
        primaryjoin=(positionLanguage.c.languageId == id),
        lazy='dynamic',
        overlaps='languages'
    )

    def getAllLanguages():
        langList = ([])
        for lang in Language.query.all():
            langList.append(lang)
        return langList


class Field(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(40))
    students = db.relationship(
        'Student',
        secondary=studentField,
        primaryjoin=(studentField.c.fieldId == id),
        lazy='dynamic',
        overlaps='fields'
    )
    positions = db.relationship(
        'Position',
        secondary=positionField,
        primaryjoin=(positionField.c.fieldId == id),
        lazy='dynamic',
        overlaps='fields'
    )

    def getAllFields():
        fieldList = ([])
        for field in Field.query.all():
            fieldList.append(field)
        return fieldList

class Position(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(60))
    professorId = db.Column(db.Integer, db.ForeignKey('professor.id'))
    weeklyHours = db.Column(db.Integer)
    description = db.Column(db.String(2000))
    languages = db.relationship(
        'Language',
        secondary=positionLanguage,
        primaryjoin=(positionLanguage.c.positionId == id),
        lazy='dynamic',
        overlaps='positions'
    )
    fields = db.relationship(
        'Field',
        secondary=positionField,
        primaryjoin=(positionField.c.positionId == id),
        lazy='dynamic',
        overlaps='positions'
    )
    applications = db.relationship('Application', backref='position', lazy='dynamic')

    def addLanguage(self, lang):
        if not self.needsLanguage(lang):
            self.languages.append(lang)
        
    def addField(self, field):
        if not self.hasField(field):
            self.fields.append(field)

    def needsLanguage(self, lang):
        self.languages.filter_by(id=lang.id).count() > 0

    def hasField(self, field):
        self.fields.filter_by(id=field.id).count() > 0

class Application(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    studentId = db.Column(db.Integer, db.ForeignKey('student.id'))
    positionId = db.Column(db.Integer, db.ForeignKey('position.id'))
    recomendingProfName = db.Column(db.String(80))
    recomendingProfEmail = db.Column(db.String(100))
    applyDate = db.Column(db.DateTime, default=datetime.utcnow)
    decisionDate = db.Column(db.DateTime)
    statement = db.Column(db.String(1000))
    status = db.Column(db.String(20), default='Pending')

class Department(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50))
    headId = db.Column(db.Integer)
    professors = db.relationship('Professor', backref='department', lazy='dynamic')
