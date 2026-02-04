from flask  import Flask
from application.database import db #step 3
from werkzeug.security import generate_password_hash
from flask_login import LoginManager
from application.models import Student
app = None

def create_app():
  app = Flask(__name__) #step 1
  app.debug=True #step 1
  app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///inventory.sqlite3'#step3

  app.secret_key = "a9a02908705922423d5bc9b2643f6cfb609565fb57151f72be3ff160bedcc4c4"

  db.init_app(app)#step3
  app.app_context().push()#step 1
  return app

app = create_app()


login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
@login_manager.user_loader
def load_user(student_id):
  return Student.query.get(int(student_id))


from application.controllers import * #step 2
# from application.models import * not required
from application.models import Admin   

if __name__ == '__main__': #run this app only when invoked.
  with app.app_context():
    db.create_all()
    Manager=Admin.query.first()
    if Manager is None:
      Manager=Admin(username="Manager1",email="manager@user.com",  password=generate_password_hash("1234"))
      db.session.add(Manager)
      db.session.commit()
  app.run()