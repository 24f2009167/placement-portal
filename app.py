from flask  import Flask
from application.database import db #step 3
from werkzeug.security import generate_password_hash
from application.models import Student
import os
from werkzeug.utils import secure_filename
app = None

def create_app():
  app = Flask(__name__) #step 1
  app.debug=True #step 1
  app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///inventory.sqlite3'#step3

  app.secret_key = os.environ.get("SECRET_KEY", "dev-secret")

  app.config["UPLOAD_FOLDER"] = os.path.join(app.root_path, "static", "resumes")
  app.config['ALLOWED_EXTENSIONS'] = {'pdf'}
  app.config['MAX_CONTENT_LENGTH'] = 2 * 1024 * 1024
  os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

  db.init_app(app)#step3
  app.app_context().push()#step 1
  return app

app = create_app()
from flask_login import LoginManager
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"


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