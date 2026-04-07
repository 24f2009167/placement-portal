from datetime import datetime, timezone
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
        applications = db.relationship("Application", backref="student", lazy=True)  #we need to add relationships so that i can leter access student.applications(all applications of a student) and application.student(student who applied)
        placements = db.relationship("Placement", backref="student", lazy=True)#student.placement(final placements of students) placement.student(student who got placed)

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
      drives = db.relationship("PlacementDrive", backref="company", lazy=True)   #company.drives(all drives posted by company) and drive.company(company who posted the drive)

class PlacementDrive(db.Model):
      drive_id = db.Column(db.Integer, primary_key = True)
      company_id=db.Column(db.Integer, db.ForeignKey("company.company_id"), nullable=False)
      job_title=db.Column(db.String(), nullable = False)
      job_description=db.Column(db.String(), nullable = False)
      eligibility_criteria =  db.Column(db.String(), nullable = False)
      application_deadline = db.Column(db.Date, nullable= False)
      salary = db.Column(db.String(), nullable = False)
      is_active = db.Column(db.Boolean, default=True)
      status = db.Column(db.String(), nullable=False, default="pending")
      created_on = db.Column(db.DateTime, default=datetime.now(timezone.utc))
      applications = db.relationship("Application", backref="drive", lazy=True) #drive.applications(al applications for a drive) applications.drive(drive applied to)
      placements = db.relationship("Placement", backref="drive", lazy=True) #drive.placements(students finally placed) placement.drive(drive through which placement happened)

class Application(db.Model):
      application_id=db.Column(db.Integer, primary_key=True)
      student_id = db.Column(db.Integer, db.ForeignKey("student.student_id"), nullable = False)
      drive_id=db.Column(db.Integer, db.ForeignKey("placement_drive.drive_id"), nullable=False)          #By default, SQLAlchemy creates table names like this:  Company to company,  Student to student, PlacementDrive to placement_drive
      applied_on=db.Column(db.DateTime, default=datetime.now(timezone.utc))
      status=db.Column(db.String(), nullable=False, default="Applied")      
      __table_args__ = (
        db.UniqueConstraint('student_id', 'drive_id', name='unique_student_drive'),
    )

class Placement(db.Model):
      placement_id = db.Column(db.Integer, primary_key=True)
      student_id = db.Column(db.Integer, db.ForeignKey("student.student_id"), nullable = False)
      drive_id = db.Column(db.Integer, db.ForeignKey("placement_drive.drive_id"), nullable = False)
      placed_on = db.Column(db.DateTime, default=datetime.now(timezone.utc))
      __table_args__=(
            db.UniqueConstraint("student_id", 'drive_id', name='unique_placement'),
      )
# why we need relationships
# without relationships querieng the models is manual and time taking
# for eg: Application.query.filter_by(student_id=student_id).all()
# but now student.application will do 
