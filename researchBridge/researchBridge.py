from app import create_app, db
from flask_login import current_user
from config import Config
from app.model.models import Language, Field, Department, Professor

app = create_app(Config)

@app.before_request
def initDB(*args, **kwargs):
    if app._got_first_request:
        db.create_all()
    if Language.query.count() == 0:
        langs = ['Python', 'Java', 'Rust', 'C', 'C++', 'Assembly']
        for lang in langs:
            db.session.add(Language(name=lang))
        db.session.commit()
    if Field.query.count() == 0:
        fields = ['Machine Learning', 'Distributed Computing', 'Electrical Engineering', 'Biology', 'Physics', 'Robotics']
        for field in fields:
            db.session.add(Field(name=field))
        db.session.commit()
    if Department.query.count() == 0:
        depts = ['Computer Science', 'Phyisics', 'Biology']
        admin1 = Professor(username='admin1', firstName='admin1', lastName='admin1', email='admin1@email.com', userType='Professor', isHead=True, isVerified=True)
        admin1.set_password('admin1')
        admin2 = Professor(username='admin2', firstName='admin2', lastName='admin2', email='admin2@email.com', userType='Professor', isHead=True, isVerified=True)
        admin2.set_password('admin2')
        admin3 = Professor(username='admin3', firstName='admin3', lastName='admin3', email='admin3@email.com', userType='Professor', isHead=True, isVerified=True)
        admin3.set_password('admin3')
        db.session.add(admin1)
        db.session.add(admin2)
        db.session.add(admin3)
        db.session.commit()
        for i in range(3):
            db.session.add(Department(name=depts[i], headId=i+1))
        db.session.commit()
        admin1.departmentId = 1
        admin2.departmentId = 2
        admin3.departmentId = 3
        db.session.add(admin1)
        db.session.add(admin2)
        db.session.add(admin3)
        db.session.commit()


@app.before_request
def before_request():
    if current_user.is_authenticated:
        # current_user.last_seen = datetime.utcnow()
        # db.session.add(current_user)
        # db.session.commit()
        pass

if __name__ == "__main__":
    app.run(debug=True, port = 3000)