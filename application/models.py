from datetime import datetime
from application.database import db 


class Admin(db.Model):
    admin_id = db.Column(db.Integer, primary_key = True)
    username = db.Column(db.String(), unique=True, nullable = False)
    email=db.Column(db.String(), unique=True, nullable=False)
    password=db.Column(db.String(), nullable=False)

class Student(db.Model):
        student_id = db.Column(db.Integer, primary_key=True)
        name = db.Column(db.String(), nullable=False)
        email = db.Column(db.String(),unique = True, nullable=False)
        password=db.Column(db.String(), nullable=False)
        phone= db.Column(db.String())
        cgpa = db.Column(db.Float)
        branch = db.Column(db.String())
        year = db.Column(db.Integer)
        resume = db.Column(db.String())
        is_active=db.Column(db.Boolean, default=True)

class Company(db.Model):
      company_id = db.Column(db.Integer, primary_key = True)
      company_name = db.Column(db.String(), nullable=False)
      email = db.Column(db.String(), unique = True, nullable=False)
      password = db.Column(db.String(), nullable=False)
      hr_name = db.Column(db.String(), nullable=False)
      website = db.Column(db.String(), nullable=False)
      approval_status = db.Column(db.String(), nullable=False, default="pending")
      is_blacklisted = db.Column(db.Boolean, default=False)
      registered_on=db.Column(db.DateTime, default=datetime.utcnow)

class PlacementDrive(db.Model):
      drive_id = db.Column(db.Integer, primary_key = True)
      company_id=db.Column(db.Integer, db.ForeignKey("company.company_id"), nullable=False)
      job_title=db.Column(db.String(), nullable = False)
      job_description=db.Column(db.String(), nullable = False)
      eligibility_criteria =  db.Column(db.String(), nullable = False)
      application_deadline = db.Column(db.Date, nullable= False)
      status = db.Column(db.String(), nullable=False, default="pending")
      created_on = db.Column(db.DateTime, default=datetime.utcnow)

class Application(db.Model):
      application_id=db.Column(db.Integer, primary_key=True)
      student_id = db.Column(db.Integer, db.ForeignKey("student.student_id"), nullable = False)
      drive_id=db.Column(db.Integer, db.ForeignKey("placement_drive.drive_id"), nullable=False)          #By default, SQLAlchemy creates table names like this:  Company to company,  Student to student, PlacementDrive to placement_drive
      applied_on=db.Column(db.DateTime, default=datetime.utcnow)
      status=db.Column(db.String(), nullable=False, default="Applied")      
      __table_args__ = (
        db.UniqueConstraint('student_id', 'drive_id', name='unique_student_drive'),
    )

