from flask import Flask, render_template,redirect,request, flash,session, send_from_directory, abort, send_file
from flask import current_app as app #it refers to the app object created
from .models import * # both resides in same folder
from application.database import db
from datetime import datetime,timedelta, date
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import io
from flask_login import UserMixin, login_user, current_user, logout_user, login_required
from app import login_manager

class User(UserMixin):
    def __init__(self, id, role):
        self.real_id = id
        self.role = role

    def get_id(self):
        return f"{self.role}-{self.real_id}"

    @property
    def id(self):
        return self.real_id

@login_manager.user_loader
def load_user(user_id):
    role, real_id = user_id.split("-")
    real_id = int(real_id)

    if role == "student":
        student = Student.query.get(real_id)
        if student:
            return User(student.student_id, "student")

    elif role == "company":
        company = Company.query.get(real_id)
        if company:
            return User(company.company_id, "company")

    elif role == "admin":
        admin = Admin.query.get(real_id)
        if admin:
            return User(admin.admin_id, "admin")

    return None
#this is my login route:
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")
        role = request.form.get("role")

        if not role:  #if the role is not selected
            flash("Please select a role")
            return redirect("/login")
        if not email or not password:
            flash("Email and password are required")
            return redirect("/login")
        
        user = None  #when the role is not selected

        if role == "student":#if the role selected is student
            user = Student.query.filter_by(email=email).first() 

            if not user:
                flash("Student not found")
                return redirect("/login")
            if not user.is_active:
                flash("Your account is deactivated by admin.")
                return redirect("/login")
            
        elif role == "company": #if the role selected is company
            user = Company.query.filter_by(email=email).first()
            if not user:
                flash("Company not found")
                return redirect("/login")
            if user.approval_status == "pending":
                flash("Company not approved yet")
                return redirect("/login")
            if user.approval_status == "rejected":
                flash("Company is rejected please contact Admin email: manager@user.com")
                return redirect("/login")
            if user.is_blacklisted == True:
                flash("Company is blacklisted")
                return redirect("/login")
        
        elif role == "admin": #if the role selected is admin
            user = Admin.query.filter_by(email=email).first()
            if not user:
                flash("Admin not found")
                return redirect("/login")
            
        else:
            flash("Invalid role")
            return redirect("/login")
        
        # if user.password != password:
        #     flash("Incorrect password")
        #     return redirect("/login")
        # adding hashed passwords for the sake of security
        if not check_password_hash(user.password, password):   #check_hash_password is a function from werkzeug.security in flask that comapres the hashed apssword stored in the database in user.password and the plain text password the user stored.
            flash("Incorrect password")
            return redirect("/login")  
    
        if role == "student":
            user_obj = User(user.student_id, "student")
        elif role == "company":
            user_obj = User(user.company_id, "company")
        else:
            user_obj = User(user.admin_id, "admin")

        login_user(user_obj)

        if role == "student":
            return redirect("/student/dashboard")
        elif role == "company":
            return redirect("/company/dashboard")
        else:
            return redirect("/admin/dashboard")           
                
    return render_template("login.html")        


#this is the logout route
@app.route("/logout")
@login_required
def logout():
    logout_user()
    session.pop('_flashes', None)
    return redirect("/login")


#this is the route for the students to register
@app.route("/register/student", methods=["GET", "POST"]) # this accepts two type of requests one is GET which shows the registration form and POST which is used to process the submitted form
def student_register():
    if request.method== "POST":#this means if the form is submitted get the data from the form
        name=request.form.get("name")
        email=request.form.get("email")
        password=request.form.get("password")
        phone=request.form.get("phone")
        branch=request.form.get("branch")
        year=request.form.get("year")
        cgpa=request.form.get("cgpa")

        if not name or not email or not password or not phone or not branch or not year or not cgpa:#if any of these foelds is missing flash this message
            flash("All fields are mandatory")
            return redirect("/register/student")
        
        student_exist = Student.query.filter_by(email=email).first() #this query checks if the student already exist with the help of email
        if student_exist:
            flash("Student already registered") #if the student already exist
            return redirect("/register/student")
        if not phone.isdigit() or len(phone) != 10:
            flash("Invalid phone number")
            return redirect("/register/student")
        try:
            cgpa = float(cgpa)
        except:
            flash("Invalid CGPA")
            return redirect("/register/student")
                
        student = Student(name=name, email=email,  password=generate_password_hash(password), phone=phone, branch=branch, year=int(year), cgpa=float(cgpa), is_active=True)#else create a new student object and generate hashed password and year is converted to integer and cgpa is converted to float.
        db.session.add(student)#add the student to the database 
        db.session.commit()#permanently save that

        flash("Registration completed please login")#after successful registration flash
        return redirect("/login")
    return render_template("register_student.html")


#this is the route for company registration 
@app.route("/register/company", methods=["GET", "POST"])
def company_register():
    if request.method== "POST":
        company_name=request.form.get("company_name")
        email=request.form.get("email")
        password=request.form.get("password")
        hr_name = request.form.get("hr_name")
        website = request.form.get("website")


        if not company_name or not email or not password or not hr_name or not website:
            flash("All fields are mandatory")
            return redirect("/register/company")
        if len(password) < 6:
            flash("Password must be at least 6 characters")
            return redirect("/register/company")
        if not website.startswith("http"):
            flash("Enter a valid website URL")
            return redirect("/register/company")
        if len(hr_name) < 2:
            flash("Enter a valid HR name")
            return redirect("/register/company")
        
        company_exist = Company.query.filter_by(email=email).first()
        if company_exist:
            flash("Company already registered")
            return redirect("/register/company")
        
        company = Company(company_name=company_name, email=email,  password=generate_password_hash(password), website = website, hr_name=hr_name, approval_status = "pending")
        db.session.add(company)
        db.session.commit()
 
        flash("Registration completed please login once approved")
        return redirect("/login")
    return render_template("register_company.html")

#<-------------------ABOVE  WAS EVERYTHING USED TO LOG IN, LOG OUT AND REGISTRATION--------------------------------------------------->

#NOW THIS IS WHERE THE DASHBOARDS STARTS

#<----------------------THIS IS MY COMPANY DASHBOARD---------------------------------------->

@app.route("/company/dashboard")
@login_required
def company_dashboard():
    if current_user.role != "company":
        return "Unauthorized", 403
    company_id = current_user.id
    #it looks in the company table and then provides the row whose company_id matches the logged-in company .first()  is used to return a single object.
    company = Company.query.filter_by(company_id=company_id).first()
    #this looks in the placement drive table and provides all the placement drives posted by the company
    drives = PlacementDrive.query.filter(PlacementDrive.company_id == company_id,PlacementDrive.status == "approved", PlacementDrive.application_deadline >= datetime.today().date()).order_by(PlacementDrive.application_deadline.asc()).all()
    #Now here we join two tables and Application.query(starts from the application table and .join(PlacementDrive)) this connect applications with drives and .all() return all the matching records
    applications = (Application.query.join(PlacementDrive).filter(PlacementDrive.company_id == company_id).all())
    #here the html is rendered and the values on the right side are the values or python abjects i fetched from the database and on the left side there are the names HTML will  use to access those.
    active_drives = len(drives)
    return render_template("company_dash.html", company=company, drives=drives, applications = applications, active_drives=active_drives)


#----------------THIS ROUTE LET THE COMPANY CREATE IT'S OWN DRIVES ONLY IF THE COMPANY IS APPROVED---------------
@app.route("/company/create_drive", methods=["GET", "POST"])
@login_required
def create_drive():
    if current_user.role != "company":
        return "Unauthorized", 403

    company_id = current_user.id

    company = Company.query.get(company_id)

    if company.approval_status != "approved":
        flash("Your company is not approved to create placement drives yet.")
        return redirect("/company/dashboard")

    next_url = request.args.get("next")

    if request.method == "POST":
        job_title = request.form.get("job_title")
        job_description = request.form.get("job_description")
        eligibility_criteria = request.form.get("eligibility_criteria")
        application_deadline = request.form.get("application_deadline")
        salary = request.form.get("salary")

        application_deadline = datetime.strptime(application_deadline, "%Y-%m-%d").date()

        if not job_title or not job_description or not eligibility_criteria or not application_deadline:
            flash("All fields are mandatory")
            return redirect(f"/company/create_drive?next={next_url}" if next_url else "/company/create_drive")

        drive = PlacementDrive(
            company_id=company_id,
            job_title=job_title,
            job_description=job_description,
            eligibility_criteria=eligibility_criteria,
            application_deadline=application_deadline,
            salary=salary,
            status="pending"
        )

        db.session.add(drive)
        db.session.commit()

        flash("Placement drive created and sent for admin approval")
        return redirect(next_url if next_url else "/company/dashboard")

    return render_template("create_drive.html", next_url=next_url)

@app.route("/company/application/<int:app_id>/shortlist", methods = ["POST"])
@login_required
def approve_application(app_id):
    if current_user.role != "company":
        return "Unauthorized", 403
    application = Application.query.get_or_404(app_id)
    if application.drive.company_id != current_user.id:
        abort(403)
    application.status ="Shortlisted"
    db.session.commit()
    return redirect("/application/company")

@app.route("/company/application/<int:app_id>/reject", methods= ["POST"])
@login_required
def reject_application(app_id):
    if current_user.role != "company":
        return "Unauthorized", 403
    application = Application.query.get_or_404(app_id)
    if application.drive.company_id != current_user.id:
     abort(403)
    application.status = "Rejected"
    db.session.commit()
    return redirect("/application/company")

@app.route("/edit/company/details", methods=["GET", "POST"])
@login_required
def edit_company_details():
    if current_user.role != "company":
        return "Unauthorized", 403

    company_id = current_user.id
    company = Company.query.get(company_id)
    if request.method == "POST":
        company.company_name = request.form.get("company_name")
        company.hr_name = request.form.get("hr_name")
        company.email = request.form.get("email")
        company.website = request.form.get("website") 
        db.session.commit()
        return redirect("/company/dashboard")
    return render_template("edit_company_profile.html",company=company)    

@app.route("/drive/company")
@login_required
def my_drive():
    if current_user.role != "company":
        return "Unauthorized", 403

    company_id = current_user.id
    if not company_id:
        return redirect("/login")

    company = Company.query.filter_by(company_id=company_id).first()
    next_url = request.args.get("next")

    search = request.args.get("search", "")
    status = request.args.get("status", "")

    query = PlacementDrive.query.filter(PlacementDrive.company_id == company_id)

    if search:
        query = query.filter(PlacementDrive.job_title.ilike(f"%{search}%"))

    if status:
        query = query.filter(PlacementDrive.status == status)

    drives = query.order_by(PlacementDrive.application_deadline.desc()).all()

    return render_template(
        "company_drives.html",
        company=company,
        drives=drives,
        next_url=next_url,
        current_date=date.today()
    )


@app.route("/company/drive/details/<int:drive_id>")
@login_required
def company_view_drive(drive_id):
    if current_user.role != "company":
        return "Unauthorized", 403
    drive = PlacementDrive.query.get(drive_id)
    next_url = request.args.get("next")
    return render_template("drive_details_company.html", drive = drive, next_url=next_url)


@app.route("/application/company")
@login_required
def all_applications():
    if current_user.role != "company":
        return "Unauthorized", 403

    company_id = current_user.id
    search = request.args.get("search")
    status = request.args.get('status')
    if not company_id:
        return redirect("/login")
    applications = Application.query.join(PlacementDrive).join(Student).filter(PlacementDrive.company_id == company_id).order_by(PlacementDrive.application_deadline.desc())
    if search:
        applications = applications.filter(Student.name.ilike(f"%{search}%"))
    if status:
        applications = applications.filter(Application.status == status)

    applications = applications.all()
    return render_template("company_application.html", applications=applications, search=search, status=status)

@app.route("/all/students/company")
@login_required
def all_students_company():
    if current_user.role != "company":
        return "Unauthorized", 403
    search = request.args.get("search")
    query = Student.query
    if search:
        query = query.filter(Student.name.ilike(f"%{search}%"))

    students = query.all()
    return render_template("all_students_company.html", search=search, students=students)

@app.route("/student/details/company/<int:student_id>")
@login_required
def student_details_company(student_id):
    if current_user.role != "company":
        return "Unauthorized", 403
    student = Student.query.get(student_id)
    next_url = request.args.get("next")
    return render_template("student_details_company.html", student = student, next_url=next_url)

@app.route("/mark_placed/<int:application_id>", methods=["POST"])
@login_required
def mark_placed(application_id):
    if current_user.role != "company":
        return "Unauthorized", 403
    application = Application.query.get(application_id)
    if application.drive.company_id != current_user.id:
        abort(403)

    # prevent duplicate (extra safety, even though DB handles it)
    existing = Placement.query.filter_by(
        student_id=application.student_id,
        drive_id=application.drive_id
    ).first()

    if existing:
        return redirect(request.referrer)

    placement = Placement(
        student_id=application.student_id,
        drive_id=application.drive_id
    )

    db.session.add(placement)
    application.status = "Placed"

    db.session.commit()

    return redirect(request.referrer)

@app.route("/api/company/chart")
@login_required
def company_chart_data():
    if current_user.role != "company":
        return "Unauthorized", 403

    company_id = current_user.id

    drives = PlacementDrive.query.filter_by(company_id=company_id).all()

    labels = []
    values = []

    for drive in drives:
        count = Application.query.filter_by(drive_id=drive.drive_id).count()

        labels.append(drive.job_title[:10])
        values.append(count)

    return {
        "labels": labels,
        "values": values
    }

@app.route("/company/drive/<int:drive_id>/close", methods=["POST"])
@login_required
def close_drive(drive_id):
    if current_user.role != "company":
        return "Unauthorized", 403

    drive = PlacementDrive.query.get_or_404(drive_id)

    if drive.company_id != current_user.id:
        abort(403)

    drive.is_active = False
    db.session.commit()

    return redirect(request.referrer)


#<------------------------HERE THE COMPANY DASHBOARD ROUTES ENDS--------------------------------->



#<-------------------------STUDENT DASHBOARD'S ROUTES START FROM HERE------------------------------->

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']


@app.route("/student/dashboard")
@login_required
def student_dashboard():
    if current_user.role != "student":
        return "Unauthorized", 403

    student_id = current_user.id
    student = Student.query.get(student_id)

    today = date.today()

    # Find all drives this student has applied to
    applied_drive_ids = db.session.query(
        Application.drive_id
    ).filter(
        Application.student_id == student_id
    ).subquery()

    # Show:
    # 1. Approved, active drives whose deadline has not passed
    # OR
    # 2. Any drive the student has already applied to
    drives = PlacementDrive.query.filter(
        (
            (PlacementDrive.status == "approved") &
            (PlacementDrive.is_active == True) &
            (PlacementDrive.application_deadline >= today)
        ) |
        (
            PlacementDrive.drive_id.in_(applied_drive_ids)
        )
    ).order_by(
        PlacementDrive.application_deadline.asc()
    ).all()

    applications = Application.query.filter_by(
        student_id=student_id
    ).all()

    drive_status = {
        app.drive_id: app.status
        for app in applications
    }

    return render_template(
        "student_dash.html",
        drives=drives,
        applications=applications,
        student=student,
        drive_status=drive_status,
        current_date=today
    )


@app.route("/apply/<int:drive_id>", methods=["POST"])
@login_required
def apply_drive(drive_id):
    if current_user.role != "student":
        return "Unauthorized", 403

    drive = PlacementDrive.query.get_or_404(drive_id)
    student_id = current_user.id
    today = date.today()

    if drive.status != "approved" or not drive.is_active or drive.application_deadline < today:
        flash("You cannot apply to this drive.")
        return redirect("/student/dashboard")

    existing_application = Application.query.filter_by(
        student_id=student_id,
        drive_id=drive_id
    ).first()

    if existing_application:
        flash("You have already applied for this drive")
        return redirect("/student/dashboard")

    application = Application(student_id=student_id, drive_id=drive_id)

    db.session.add(application)
    db.session.commit()

    flash("Application submitted successfully")
    return redirect("/student/dashboard")
# @app.route("/student/drive/<int:drive_id>")
# @login_required(role="student")
# def view_all_drive_student(drive_id):
#     drive = PlacementDrive.query.filter_by(status="approved").all()
#     if drive.status != "approved":
#        flash("This drive is not available")
#        return redirect("/student/dashboard")
#     next_url = request.args.get("next")
    
#     return render_template("drive_details_student.html", drive= drive, next_url=next_url)         

#--------------THIS IS TO FETCH DRIVE DETAILS---------------------
@app.route("/student/drive/<int:drive_id>")
@login_required
def view_all_drive_student(drive_id):
    if current_user.role != "student":
        return "Unauthorized", 403
    drive = PlacementDrive.query.get(drive_id)

    if not drive:
        flash("Drive not found")
        return redirect("/student/dashboard")

    if drive.status != "approved":
        flash("This drive is not available")
        return redirect("/student/dashboard")

    next_url = request.args.get("next")

    return render_template(
        "drive_details_student.html",
        drive=drive,
        next_url=next_url
    )
@app.route("/student/company/<int:company_id>")
@login_required
def view_company_student(company_id):
    if current_user.role != "student":
        return "Unauthorized", 403
    company = Company.query.get(company_id)
    if not company:
        flash("Company not found")
        return redirect("/admin/dashboard")
    next_url = request.args.get("next")
    
    return render_template("company_details_student.html", company = company, next_url=next_url)

@app.route("/student/companies")
@login_required
def student_companies():
    if current_user.role != "student":
        return "Unauthorized", 403
    status = request.args.get("status", "approved")
    search = request.args.get("search")
    query = Company.query   # ← start ONE query
    # status filter
    if status == "approved":
        query = query.filter(
            Company.approval_status == "approved",
            Company.is_blacklisted == 0
        )
    # search filter (THIS is the only thing you wanted to add)
    if search:
        query = query.filter(
            Company.company_name.ilike(f"%{search}%")
        )
    companies = query.all()   # ← execute ONCE
    return render_template(
        "student_companies.html",
        companies=companies,
        status=status,
        search=search
    )

#----------------THIS IS FOR DRIVE DASHBOARD-----------------

@app.route("/student/drives")
@login_required
def student_drives():
    if current_user.role != "student":
        return "Unauthorized", 403

    search = request.args.get("search")
    filter_type = request.args.get("filter")

    today = date.today()
    soon_limit = today + timedelta(days=3)

    # Only approved, active drives with deadlines that have not passed
    query = PlacementDrive.query.filter(
        PlacementDrive.status == "approved",
        PlacementDrive.is_active == True,
        PlacementDrive.application_deadline >= today
    )

    if search:
        query = query.filter(
            PlacementDrive.job_title.ilike(f"%{search}%")
        )

    if filter_type == "soon":
        query = query.filter(
            PlacementDrive.application_deadline <= soon_limit
        ).order_by(PlacementDrive.application_deadline.asc())

    elif filter_type == "latest":
        query = query.order_by(
            PlacementDrive.application_deadline.desc()
        )

    else:
        query = query.order_by(
            PlacementDrive.application_deadline.asc()
        )

    drives = query.all()

    return render_template(
        "student_drives.html",
        drives=drives,
        search=search,
        filter=filter_type,
        current_date=today
    )


@app.route("/student/drive/details/<int:drive_id>")
@login_required
def view_drive_student(drive_id):
    if current_user.role != "student":
        return "Unauthorized", 403
    next_url = request.args.get("next")
    drive = PlacementDrive.query.get(drive_id)
    return render_template("drive_details_student.html", drive = drive, next_url=next_url)

#-----------THIS IS FOR THE APPLICATIONS TO BE DISPLAYED FOR STUDENTS---------

@app.route("/student/application")
@login_required
def student_applications():
    if current_user.role != "student":
        return "Unauthorized", 403

    student_id = current_user.id
    status = request.args.get("status", "all")
    search = request.args.get("search", "").strip()

    query = Application.query.filter(
        Application.student_id == student_id
    )

    if status != "all":
        query = query.filter(
            Application.status == status
        )

    if search:
        query = query.join(PlacementDrive).filter(
            PlacementDrive.job_title.ilike(f"%{search}%")
        )

    applications = query.order_by(
        Application.applied_on.desc()
    ).all()

    return render_template(
        "student_applications.html",
        applications=applications,
        status=status,
        search=search
    )

@app.route("/student/edit/profile", methods=["GET", "POST"])
@login_required
def edit_student_profile():
    if current_user.role != "student":
        return "Unauthorized", 403

    student_id = current_user.id
    student = Student.query.get_or_404(student_id)

    if request.method == "POST":
        student.name = request.form.get("name")
        student.email = request.form.get("email")
        student.phone = request.form.get("phone")
        try:
            student.cgpa = float(request.form.get("cgpa"))
        except:
            flash("Invalid CGPA")
            return redirect("/student/edit/profile")
        student.branch = request.form.get("branch")
        try:
            student.year = int(request.form.get("year"))
        except:
            flash("Invalid year")
            return redirect("/student/edit/profile")
        file = request.files.get("resume")
    
        if file and file.filename != "":
            if allowed_file(file.filename):

                filename = secure_filename(file.filename)

                # Make filename unique
                filename = f"{student_id}_resume.pdf"

                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

                student.resume = filename   # Save filename in DB

            else:
                flash("Only PDF files allowed!")
                return redirect("/student/edit/profile")

        db.session.commit()

        flash("Profile updated successfully!")
        return redirect("/student/dashboard")
    
    return render_template("edit_profile_student.html", student=student)

@app.route("/resume/student/<int:student_id>")
@login_required
def view_resume(student_id):

    student = Student.query.get_or_404(student_id)

    if not student.resume:
        abort(404)

    # 🔐 Access control
    if current_user.role == "student" and current_user.id != student_id:
        abort(403)

    # admin and company can view any resume
    if current_user.role not in ["student", "admin", "company"]:
        abort(403)

    return send_from_directory(app.config['UPLOAD_FOLDER'], student.resume)

@app.route("/api/student/chart")
@login_required
def student_chart_data():
    if current_user.role != "student":
        return "Unauthorized", 403

    student_id = current_user.id

    statuses = ["Applied", "Shortlisted", "Rejected", "Placed"]
    values = []

    for status in statuses:
        count = Application.query.filter_by(
            student_id=student_id,
            status=status
        ).count()
        values.append(count)

    return {
        "labels": statuses,
        "values": values
    }


#<-------------------------HERE MY STUDENT DASHBOARDS'S ROUTES ENDS---------------------->



#<------------------------HERE MY ADMIN DASHBOARD'S ROUTES START---------------------------->

@app.route("/admin/dashboard")
@login_required
def admin_dash():
    if current_user.role != "admin":
        return "Unauthorized", 403

    total_students = Student.query.count()
    total_companies = Company.query.count()
    total_drives = PlacementDrive.query.count()
    total_applications = Application.query.count()

    pending_companies = Company.query.filter_by(approval_status="pending").all()

    pending_drives = PlacementDrive.query.filter(
        PlacementDrive.status == "pending",
        PlacementDrive.is_active == True
    ).all()

    return render_template(
        "admin_dash.html",
        pending_companies=pending_companies,
        total_students=total_students,
        total_companies=total_companies,
        total_drives=total_drives,
        total_applications=total_applications,
        pending_drives=pending_drives
    )

#routes so that admin can approve or reject company
@app.route("/admin/company/approve/<int:company_id>")
@login_required
def approve_company(company_id):
    if current_user.role != "admin":
        return "Unauthorized", 403
    company = Company.query.get(company_id)
    company.approval_status = "approved"
    db.session.commit()
    flash("Company approved successfully")
    return redirect("/admin/dashboard")

@app.route("/admin/reject/company/<int:company_id>")
@login_required
def reject_company(company_id):
    if current_user.role != "admin":
        return "Unauthorized", 403
    company = Company.query.get(company_id)
    company.approval_status = "rejected"
    db.session.commit()
    flash("Company rejected")
    return redirect("/admin/dashboard")

#routes so that admin can approve or reject placement drive
@app.route("/admin/reject/drive/<int:drive_id>", methods=["POST"])
@login_required
def reject_drive(drive_id):
    if current_user.role != "admin":
        return "Unauthorized", 403

    drive = PlacementDrive.query.get_or_404(drive_id)

    if not drive.is_active:
        flash("Cannot reject a drive closed by company.")
        return redirect(request.referrer)

    drive.status = "rejected"
    db.session.commit()

    flash("Placement drive rejected")
    return redirect(request.referrer)

@app.route("/admin/approve/drive/<int:drive_id>", methods=["POST"])
@login_required
def approve_drive(drive_id):
    if current_user.role != "admin":
        return "Unauthorized", 403

    drive = PlacementDrive.query.get_or_404(drive_id)

    if not drive.is_active:
        flash("Cannot approve a drive closed by company.")
        return redirect(request.referrer)

    drive.status = "approved"
    db.session.commit()

    flash("Placement drive approved")
    return redirect(request.referrer)

@app.route("/admin/company/<int:company_id>")
@login_required
def view_company(company_id):
    if current_user.role != "admin":
        return "Unauthorized", 403
    company = Company.query.get(company_id)
    if not company:
        flash("Company not found")
        return redirect("/admin/dashboard")
    next_url = request.args.get("next")
    
    return render_template("company_details.html", company = company, next_url=next_url)

@app.route("/drive/details/<int:drive_id>")
@login_required
def view_drive(drive_id):
    if current_user.role != "admin":
        return "Unauthorized", 403
    drive = PlacementDrive.query.get(drive_id)
    return render_template("drive_details.html", drive = drive)


# @app.route("/all/companies")
# @login_required(role="admin")
# def all_companies():
#     status = request.args.get("status", "approved")

#     if status == "approved":
#         companies = Company.query.filter(Company.approval_status == "approved", Company.is_blacklisted == False).all()
#     elif status == "rejected":
#         companies = Company.query.filter(Company.approval_status == "rejected").all()
#     elif status == "blacklisted":
#         companies = Company.query.filter(Company.is_blacklisted == True).all()
#     else:
#         companies = []

#     return render_template("all_companies.html", companies=companies, status=status)               

@app.route("/all/companies")
@login_required
def all_companies():
    if current_user.role != "admin":
        return "Unauthorized", 403
    status = request.args.get("status", "approved")
    search = request.args.get("search")

    query = Company.query   # ← start ONE query

    # status filter
    if status == "approved":
        query = query.filter(
            Company.approval_status == "approved",
            Company.is_blacklisted == False
        )
    elif status == "rejected":
        query = query.filter(Company.approval_status == "rejected")
    elif status == "blacklisted":
        query = query.filter(Company.is_blacklisted == True)
    elif status == "pending":
        query = query.filter(Company.approval_status == "pending")    
    else:
        query = query.filter(False)

    # search filter (THIS is the only thing you wanted to add)
    if search:
        query = query.filter(
            Company.company_name.ilike(f"%{search}%")
        )

    companies = query.all()   # ← execute ONCE

    return render_template(
        "all_companies.html",
        companies=companies,
        status=status,
        search=search
    )


@app.route("/admin/drive/<int:drive_id>")
@login_required
def view_all_drive(drive_id):
    if current_user.role != "admin":
        return "Unauthorized", 403
    drive = PlacementDrive.query.get(drive_id)
    if not drive:
        flash("Drive not found")
        return redirect("/admin/dashboard")
    next_url = request.args.get("next")
    
    return render_template("drive_details.html", drive= drive, next_url=next_url) 


@app.route("/all/drives")
@login_required
def all_drive():
    if current_user.role != "admin":
        return "Unauthorized", 403

    status = request.args.get("status", "approved")
    search = request.args.get("search")
    current_date = date.today()

    query = PlacementDrive.query

    if status == "approved":
        query = query.filter(PlacementDrive.status == "approved")
    elif status == "rejected":
        query = query.filter(PlacementDrive.status == "rejected")
    elif status == "pending":
        query = query.filter(PlacementDrive.status == "pending")
    else:
        query = query.filter(False)

    if search:
        query = query.filter(
            PlacementDrive.job_title.ilike(f"%{search}%")
        )

    drives = query.order_by(PlacementDrive.application_deadline.desc()).all()

    return render_template(
        "all_drives.html",
        drives=drives,
        status=status,
        search=search,
        current_date=current_date
    )

@app.route("/all/applications")
@login_required
def admin_applications():
    if current_user.role != "admin":
        return "Unauthorized", 403
    search = request.args.get("search")
    status = request.args.get('status')

    query = Application.query.join(Student).join(PlacementDrive).join(Company)

    if search:
        query = query.filter(Student.name.ilike(f"%{search}%"))
    if status:
        query = query.filter(Application.status == status)

    applications = query.all()

    return render_template("all_Applications.html", applications= applications, search=search, status=status)    

@app.route("/all/students")
@login_required
def all_students():
    if current_user.role != "admin":
        return "Unauthorized", 403
    search = request.args.get("search")
    status = request.args.get("status")
    query = Student.query
    if search:
        query = query.filter(Student.name.ilike(f"%{search}%"))
    if status == "active":
        query = query.filter(Student.is_active == True)
    elif status == "inactive":
        query = query.filter(Student.is_active == False)    

    students = query.all()
    return render_template("all_students.html", search=search, students=students)    

@app.route("/student/details/<int:student_id>")
@login_required
def view_student(student_id):
    if current_user.role != "admin":
        return "Unauthorized", 403
    student = Student.query.get(student_id)
    next_url = request.args.get("next")
    return render_template("student_details.html", student = student, next_url=next_url)
        
# @app.route("/student/details/<int:student_id>/resume")
# @login_required(role="admin")
# def view_student_resume(student_id):
#     student = Student.query.get_or_404(student_id)

#     if not student.resume:
#         abort(404)

#     return send_from_directory(
#         app.config["UPLOAD_FOLDER"],
#         student.resume
#     )
@app.route("/admin/company/blacklist/<int:company_id>", methods=["POST"])
@login_required
def blacklist_company(company_id):
    if current_user.role != "admin":
        return "Unauthorized", 403
    company = Company.query.get(company_id)
    company.approval_status = "blacklisted"
    company.is_blacklisted = True
    db.session.commit()

    flash(f"{company.company_name} is now blacklisted", "danger")
    next_url = request.args.get("next")
    return redirect(next_url or request.referrer or "/admin/dashboard") 

@app.route("/admin/student/<int:student_id>/deactivate", methods=["POST"])
@login_required
def deactivate_student(student_id):
    if current_user.role != "admin":
        return "Unauthorized", 403

    student = Student.query.get_or_404(student_id)

    student.is_active = False
    db.session.commit()

    flash("Student has been deactivated.")

    next_url = request.args.get("next")
    return redirect(next_url or "/all/students")

@app.route("/admin/student/<int:student_id>/activate", methods=["POST"])
@login_required
def activate_student(student_id):
    if current_user.role != "admin":
        return "Unauthorized", 403

    student = Student.query.get_or_404(student_id)

    student.is_active = True
    db.session.commit()

    flash("Student has been reactivated.")

    next_url = request.args.get("next")
    return redirect(next_url or "/all/students")

@app.route("/admin/chart/applications")
@login_required
def application_chart():
    if current_user.role != "admin":
        return "Unauthorized", 403

    statuses = ["Applied", "Shortlisted", "Placed", "Rejected"]

    values = []
    labels = []

    for status in statuses:
        count = Application.query.filter_by(status=status).count()
        if count > 0:
            values.append(count)
            labels.append(status)

    plt.figure(figsize=(6,6))
    if values:
         plt.pie(values, labels=labels, autopct='%1.1f%%')
    else:
        plt.text(0.5, 0.5, "No Data", ha='center')

    plt.title("Application Status Distribution")

    img = io.BytesIO()
    plt.savefig(img, format='png')
    img.seek(0)
    plt.close()

    return send_file(img, mimetype='image/png')

@app.route("/admin/chart/drives")
@login_required
def drive_chart():
    if current_user.role != "admin":
        return "Unauthorized", 403

    today = date.today()

    statuses = ["approved", "pending", "rejected"]

    values = []
    labels = []

    for status in statuses:
        count = PlacementDrive.query.filter(
            PlacementDrive.status == status,
            PlacementDrive.is_active == True,
            PlacementDrive.application_deadline >= today
        ).count()

        if count > 0:
            values.append(count)
            labels.append(status.capitalize())

    plt.figure(figsize=(6,6))

    if values:
        plt.pie(values, labels=labels, autopct='%1.1f%%',
                colors=['green', 'orange', 'red'])
    else:
        plt.text(0.5, 0.5, "No Data", ha='center')

    plt.title("Drive Status Distribution")

    img = io.BytesIO()
    plt.savefig(img, format='png')
    img.seek(0)
    plt.close()

    return send_file(img, mimetype='image/png')

@app.route("/admin/chart/salary")
@login_required
def salary_chart():
    if current_user.role != "admin":
        return "Unauthorized", 403

    today = date.today()

    drives = PlacementDrive.query.filter(
        PlacementDrive.status == "approved"
    ).filter(
        (PlacementDrive.is_active == True) |
        (PlacementDrive.application_deadline < today)
    ).all()

    ranges = {
        "<5": 0,
        "5-10": 0,
        "10-20": 0,
        "20+": 0
    }

    for drive in drives:
        try:
            salary = float(drive.salary.split()[0])

            if salary < 5:
                ranges["<5"] += 1
            elif salary < 10:
                ranges["5-10"] += 1
            elif salary < 20:
                ranges["10-20"] += 1
            else:
                ranges["20+"] += 1

        except:
            continue

    labels = list(ranges.keys())
    values = list(ranges.values())

    plt.figure(figsize=(6,4))

    plt.bar(labels, values)
    plt.title("Salary Distribution (Approved Drives)")
    plt.xlabel("Salary Range")
    plt.ylabel("Number of Drives")

    img = io.BytesIO()
    plt.savefig(img, format='png')
    img.seek(0)
    plt.close()

    return send_file(img, mimetype='image/png')
    

# ------------Api's first student Api's-------------

from flask import jsonify
@app.route("/api/students", methods=["GET"])
@login_required
def api_get_students():
    students = Student.query.all()

    result = []
    for s in students:
        result.append({
            "id": s.student_id,
            "name": s.name,
            "email": s.email,
            "phone": s.phone,
            "branch": s.branch,
            "year": s.year,
            "cgpa": s.cgpa,
            "is_active": s.is_active
        })
    return jsonify(result)    

@app.route("/api/students/<int:id>", methods=["GET"])
@login_required
def api_get_student(id):
    student = Student.query.get_or_404(id)

    return jsonify({
        "id": student.student_id,
        "name": student.name,
        "email": student.email,
        "cgpa": student.cgpa,
        "branch": student.branch,
        "year": student.year
    })

@app.route("/api/students", methods=["POST"])
@login_required
def api_create_student():
    data = request.get_json()

    student = Student(
        name=data.get("name"),
        email=data.get("email"),
        password=generate_password_hash(data.get("password")),
        phone=data.get("phone"),
        branch=data.get("branch"),
        year=data.get("year"),
        cgpa=data.get("cgpa"),
        is_active=True
    )

    db.session.add(student)
    db.session.commit()

    return jsonify({"message": "Student created successfully"}), 201

@app.route("/api/students/<int:id>", methods=["PUT"])
@login_required
def api_update_student(id):
    student = Student.query.get_or_404(id)
    data = request.get_json()

    student.name = data.get("name", student.name)
    student.email = data.get("email", student.email)
    student.phone = data.get("phone", student.phone)
    student.branch = data.get("branch", student.branch)
    student.year = data.get("year", student.year)
    student.cgpa = data.get("cgpa", student.cgpa)

    db.session.commit()

    return jsonify({"message": "Student updated successfully"})

@app.route("/api/students/<int:id>", methods=["DELETE"])
@login_required
def api_delete_student(id):
    student = Student.query.get_or_404(id)

    db.session.delete(student)
    db.session.commit()

    return jsonify({"message": "Student deleted successfully"})

#----------Now companies--------------

@app.route("/api/companies", methods=["GET"])
@login_required
def api_get_companies():
    companies = Company.query.all()

    result = []
    for c in companies:
        result.append({
            "id": c.company_id,
            "name": c.company_name,
            "email": c.email,
            "hr_name": c.hr_name,
            "website": c.website,
            "status": c.approval_status,
            "blacklisted": c.is_blacklisted
        })

    return jsonify(result)

@app.route("/api/companies/<int:id>", methods=["GET"])
@login_required
def api_get_company(id):
    c = Company.query.get_or_404(id)

    return jsonify({
        "id": c.company_id,
        "name": c.company_name,
        "email": c.email,
        "hr_name": c.hr_name,
        "website": c.website,
        "status": c.approval_status,
        "blacklisted": c.is_blacklisted
    })

@app.route("/api/companies", methods=["POST"])
@login_required
def api_create_company():
    data = request.get_json()

    company = Company(
        company_name=data.get("company_name"),
        email=data.get("email"),
        password=generate_password_hash(data.get("password")),
        hr_name=data.get("hr_name"),
        website=data.get("website"),
        approval_status="pending"
    )

    db.session.add(company)
    db.session.commit()

    return jsonify({"message": "Company created"}), 201

@app.route("/api/companies/<int:id>", methods=["PUT"])
@login_required
def api_update_company(id):
    company = Company.query.get_or_404(id)
    data = request.get_json()

    company.company_name = data.get("company_name", company.company_name)
    company.email = data.get("email", company.email)
    company.hr_name = data.get("hr_name", company.hr_name)
    company.website = data.get("website", company.website)

    db.session.commit()

    return jsonify({"message": "Company updated"})

@app.route("/api/companies/<int:id>", methods=["DELETE"])
@login_required
def api_delete_company(id):
    company = Company.query.get_or_404(id)

    db.session.delete(company)
    db.session.commit()

    return jsonify({"message": "Company deleted"})

#-----------now application apis-----------
@app.route("/api/applications", methods=["GET"])
@login_required
def api_get_applications():
    apps = Application.query.all()

    result = []
    for a in apps:
        result.append({
            "id": a.application_id,
            "student_id": a.student_id,
            "drive_id": a.drive_id,
            "status": a.status,
            "applied_on": str(a.applied_on)
        })

    return jsonify(result)

@app.route("/api/applications/<int:id>", methods=["GET"])
@login_required
def api_get_application(id):
    a = Application.query.get_or_404(id)

    return jsonify({
        "id": a.application_id,
        "student_id": a.student_id,
        "drive_id": a.drive_id,
        "status": a.status,
        "applied_on": str(a.applied_on)
    })

@app.route("/api/applications", methods=["POST"])
@login_required
def api_create_application():
    data = request.get_json()

    app_obj = Application(
        student_id=data.get("student_id"),
        drive_id=data.get("drive_id"),
        status="Applied"
    )

    db.session.add(app_obj)
    db.session.commit()

    return jsonify({"message": "Application created"}), 201

@app.route("/api/applications/<int:id>", methods=["PUT"])
@login_required
def api_update_application(id):
    app_obj = Application.query.get_or_404(id)
    data = request.get_json()

    app_obj.status = data.get("status", app_obj.status)

    db.session.commit()

    return jsonify({"message": "Application updated"})

@app.route("/api/applications/<int:id>", methods=["DELETE"])
@login_required
def api_delete_application(id):
    app_obj = Application.query.get_or_404(id)

    db.session.delete(app_obj)
    db.session.commit()

    return jsonify({"message": "Application deleted"})