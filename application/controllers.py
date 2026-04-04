from application.utils import login_required
from flask import Flask, render_template,redirect,request, session, flash, send_from_directory, abort, send_file
from flask import current_app as app #it refers to the app object created
from .models import * # both resides in same folder
from application.database import db
from datetime import datetime,timedelta
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import io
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
        if len(password) < 6:
            flash("Password must be at least 6 characters")
            return redirect("/register/student")
        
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
            session["user_id"] = user.student_id
        elif role == "company":
            session["user_id"] = user.company_id
        else:
            session["user_id"]=user.admin_id
        session["role"] = role

        if role == "student":
            return redirect("/student/dashboard")
        elif role == "company":
            return redirect("/company/dashboard")
        else:
            return redirect("/admin/dashboard")           
                
    return render_template("login.html")        


#this is the logout route
@app.route("/logout")
@login_required()
def logout():
    session.clear() #this is what removes everything stored in the session, the session contains things like user_id, rle and login_status by clearing session the app forgets who the user is and user is no longer considered logged in 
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
@login_required(role="company")
def company_dashboard():
    #when the company logs in its ID is stored in session and fetches that ID so you know which ccomapny is cuttently using the system
    company_id = session.get("user_id")
    if not company_id:
        return redirect("/login") 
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
@login_required(role="company")
def create_drive():
    company_id = session.get("user_id")#Get the logged in companies id

    company = Company.query.get(company_id)#fetch companies record

     #this code of block prvents unapproved companies from posting drives
    if company.approval_status != "approved":
        flash("Your company is not approved to create placement drives yet.")
        return redirect("/company/dashboard")                                                          #only approved companies can create drives

    if request.method == "POST":#now when the form is submitted read all the inputs
        job_title = request.form.get("job_title")
        job_description = request.form.get("job_description")
        eligibility_criteria = request.form.get("eligibility_criteria")
        application_deadline = request.form.get("application_deadline")
        application_deadline = datetime.strptime(application_deadline, "%Y-%m-%d").date()
        salary = request.form.get("salary")

        if not job_title or not job_description or not eligibility_criteria or not application_deadline:
            flash("All fields are mandatory")
            return redirect("/company/create_drive")

        drive = PlacementDrive(
            company_id=company_id,
            job_title=job_title,
            job_description=job_description,
            eligibility_criteria=eligibility_criteria,
            application_deadline=application_deadline,
            salary = salary,
            status="pending"
        )

        db.session.add(drive)
        db.session.commit()

        flash("Placement drive created and sent for admin approval")
        return redirect("/company/dashboard")

    return render_template("create_drive.html")

@app.route("/company/application/<int:app_id>/shortlist", methods = ["POST"])
@login_required(role="company")
def approve_application(app_id):
    application = Application.query.get_or_404(app_id)
    application.status ="Shortlisted"
    db.session.commit()
    return redirect("/application/company")

@app.route("/company/application/<int:app_id>/reject", methods= ["POST"])
@login_required(role="company")
def reject_application(app_id):
    application = Application.query.get_or_404(app_id)
    application.status = "Rejected"
    db.session.commit()
    return redirect("/application/company")

@app.route("/edit/company/details", methods=["GET", "POST"])
@login_required(role="company")
def edit_company_details():
    company_id=session.get("user_id")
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
@login_required(role="company")
def my_drive():
    company_id = session.get("user_id")
    if not company_id:
        return redirect("/login")
    company = Company.query.filter_by(company_id=company_id).first()
    next_url = request.args.get("next")
    drives = PlacementDrive.query.filter(PlacementDrive.company_id == company_id,PlacementDrive.status == "approved").order_by(PlacementDrive.application_deadline.desc()).all()
    return render_template("company_drives.html", company=company, drives=drives, next_url=next_url)

@app.route("/company/drive/details/<int:drive_id>")
@login_required(role="company")
def company_view_drive(drive_id):
    drive = PlacementDrive.query.get(drive_id)
    return render_template("drive_details_company.html", drive = drive)


@app.route("/application/company")
@login_required(role="company")
def all_applications():
    search = request.args.get("search")
    status = request.args.get('status')
    company_id=session.get("user_id")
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
@login_required(role="company")
def all_students_company():
    search = request.args.get("search")
    query = Student.query
    if search:
        query = query.filter(Student.name.ilike(f"%{search}%"))

    students = query.all()
    return render_template("all_students_company.html", search=search, students=students)

@app.route("/student/details/company/<int:student_id>")
@login_required(role="company")
def student_details_company(student_id):
    student = Student.query.get(student_id)
    next_url = request.args.get("next")
    return render_template("student_details_company.html", student = student, next_url=next_url)

@app.route("/mark_placed/<int:application_id>", methods=["POST"])
@login_required(role="company")
def mark_placed(application_id):

    application = Application.query.get(application_id)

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
@login_required(role="company")
def company_chart_data():

    company_id = session.get("user_id")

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


#<------------------------HERE THE COMPANY DASHBOARD ROUTES ENDS--------------------------------->



#<-------------------------STUDENT DASHBOARD'S ROUTES START FROM HERE------------------------------->

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

@app.route("/student/dashboard")
@login_required(role="student")
def student_dashboard():
    student_id = session.get("user_id")
    student = Student.query.get(student_id)
    approved_drives = PlacementDrive.query.filter(PlacementDrive.status == "approved", PlacementDrive.application_deadline >= datetime.now()).all()
    applications = Application.query.filter_by(student_id=student_id).all()
    drive_status = {app.drive_id: app.status for app in applications}
    return render_template("student_dash.html", drives=approved_drives, applications = applications, student = student, drive_status=drive_status)

@app.route("/apply/<int:drive_id>", methods=["POST"])
@login_required(role="student")
def apply_drive(drive_id):
    student_id = session.get("user_id")
    existing_application = Application.query.filter_by(student_id = student_id, drive_id=drive_id).first() #checks if the student had alredy applied
    if existing_application:
        flash("you have already applied for this drive")
        return redirect("/student/dashboard")
    else:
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
@login_required(role="student")
def view_all_drive_student(drive_id):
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
@login_required(role="student")
def view_company_student(company_id):
    company = Company.query.get(company_id)
    if not company:
        flash("Company not found")
        return redirect("/admin/dashboard")
    next_url = request.args.get("next")
    
    return render_template("company_details_student.html", company = company, next_url=next_url)

@app.route("/student/companies")
@login_required(role="student")
def student_companies():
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
@login_required(role="student")
def student_drives():
    search = request.args.get("search")
    filter_type = request.args.get("filter")

    today = datetime.now().date()
    soon_limit = today + timedelta(days=3)
    query = PlacementDrive.query  # ← start ONE query
    # status filter
    query = query.filter(
           PlacementDrive.status == "approved"
        )
    query = query.filter(PlacementDrive.application_deadline >= datetime.now().date())
    # search filter (THIS is the only thing you wanted to add)
    if search:
        query = query.filter(
            PlacementDrive.job_title.ilike(f"%{search}%")
        )
    if filter_type == "soon":
        query = query.filter(
            PlacementDrive.application_deadline <= soon_limit
        ).order_by(PlacementDrive.application_deadline.asc())

    elif filter_type == "latest":
        query = query.order_by(PlacementDrive.application_deadline.desc())

    else:
        query = query.order_by(PlacementDrive.application_deadline.asc())

    drives = query.all()   # ← execute ONCE
    return render_template(
        "student_drives.html",
        drives=drives,
        search=search,
        filter=filter_type
    )

@app.route("/student/drive/details/<int:drive_id>")
@login_required(role="student")
def view_drive_student(drive_id):
    next_url = request.args.get("next")
    drive = PlacementDrive.query.get(drive_id)
    return render_template("drive_details_student.html", drive = drive, next_url=next_url)

#-----------THIS IS FOR THE APPLICATIONS TO BE DISPLAYED FOR STUDENTS---------
@app.route("/student/application")
@login_required(role="student")
def student_applications():
    student_id = session.get("user_id")
    status = request.args.get("status", "all")
    search = request.args.get("search")

    query = Application.query.filter(Application.student_id == student_id)
    if status != "all":
        query = query.filter(Application.status == status)
    if search:
        query = query.join(PlacementDrive).filter(PlacementDrive.job_title.ilike(f"%{search}%"))
    applications = query.order_by(Application.applied_on.desc()).all()

    return render_template("student_applications.html", applications=applications)

@app.route("/student/edit/profile", methods=["GET", "POST"])
@login_required(role="student")
def edit_student_profile():
    student_id = session.get("user_id")
    student = Student.query.get(student_id)

    if request.method == "POST":
        student.name = request.form.get("name")
        student.email = request.form.get("email")
        student.phone = request.form.get("phone")
        student.cgpa = request.form.get("cgpa")
        student.branch = request.form.get("branch")
        student.year = request.form.get("year")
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
@login_required()
def view_resume(student_id):
    student = Student.query.get(student_id)

    if not student.resume:
        abort(404)

    role = session.get("role")

    # Access control
    if role not in ["admin", "company", "student"]:
        abort(403)

    # Optional: student can only view their own
    if role == "student" and session.get("user_id") != student_id:
        abort(403)

    return send_from_directory(app.config['UPLOAD_FOLDER'], student.resume)

@app.route("/api/student/chart")
@login_required(role="student")
def student_chart_data():

    student_id = session.get("user_id")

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
@login_required(role='admin')
def admin_dash():
    total_students = Student.query.count()
    total_companies = Company.query.count()
    total_drives = PlacementDrive.query.count()
    total_applications = Application.query.count()
    pending_companies= Company.query.filter_by(approval_status = "pending").all()
    pending_drives = PlacementDrive.query.filter_by(status="pending").all()
    return render_template("admin_dash.html", pending_companies=pending_companies, total_students=total_students, total_companies=total_companies, total_drives=total_drives, total_applications=total_applications, pending_drives=pending_drives)

#routes so that admin can approve or reject company
@app.route("/admin/company/approve/<int:company_id>")
@login_required(role = "admin")
def approve_company(company_id):
    company = Company.query.get(company_id)
    company.approval_status = "approved"
    db.session.commit()
    flash("Company approved successfully")
    return redirect("/admin/dashboard")

@app.route("/admin/reject/company/<int:company_id>")
@login_required(role="admin")
def reject_company(company_id):
    company = Company.query.get(company_id)
    company.approval_status = "rejected"
    db.session.commit()
    flash("Company rejected")
    return redirect("/admin/dashboard")

#routes so that admin can approve or reject placement drive
@app.route("/admin/reject/drive/<int:drive_id>")
@login_required(role="admin")
def reject_drive(drive_id):
    drive = PlacementDrive.query.get(drive_id)
    drive.status = "rejected"
    db.session.commit()
    flash("Placement drive rejected")
    return redirect("/admin/dashboard")

@app.route("/admin/approve/drive/<int:drive_id>")
@login_required(role="admin")
def approve_drive(drive_id):
    drive = PlacementDrive.query.get(drive_id)
    drive.status = "approved"
    db.session.commit()
    flash("Placement drive approved")
    return redirect("/admin/dashboard")

@app.route("/admin/company/<int:company_id>")
@login_required(role="admin")
def view_company(company_id):
    company = Company.query.get(company_id)
    if not company:
        flash("Company not found")
        return redirect("/admin/dashboard")
    next_url = request.args.get("next")
    
    return render_template("company_details.html", company = company, next_url=next_url)

@app.route("/drive/details/<int:drive_id>")
@login_required(role="admin")
def view_drive(drive_id):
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
@login_required(role="admin")
def all_companies():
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
@login_required(role="admin")
def view_all_drive(drive_id):
    drive = PlacementDrive.query.get(drive_id)
    if not drive:
        flash("Drive not found")
        return redirect("/admin/dashboard")
    next_url = request.args.get("next")
    
    return render_template("drive_details.html", drive= drive, next_url=next_url) 


@app.route("/all/drives")
@login_required(role="admin")
def all_drive():
    status = request.args.get("status", "approved")
    search = request.args.get("search")

    query = PlacementDrive.query  # ← start ONE query

    # status filter
    if status == "approved":
        query = query.filter(
           PlacementDrive.status == "approved"
        )
    elif status == "rejected":
        query = query.filter(PlacementDrive.status == "rejected")
    elif status == "pending":
        query = query.filter(PlacementDrive.status == "pending")    
    else:
        query = query.filter(False)

    # search filter (THIS is the only thing you wanted to add)
    if search:
        query = query.filter(
            PlacementDrive.job_title.ilike(f"%{search}%")
        )

    drives = query.all()   # ← execute ONCE

    return render_template(
        "all_drives.html",
        drives=drives,
        status=status,
        search=search
    )

@app.route("/all/applications")
@login_required(role="admin")
def admin_applications():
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
@login_required(role="admin")
def all_students():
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
@login_required(role="admin")
def view_student(student_id):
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
@login_required(role="admin")
def blacklist_company(company_id):
    company = Company.query.get(company_id)
    company.approval_status = "blacklisted"
    company.is_blacklisted = True
    db.session.commit()

    flash(f"{company.company_name} is now blacklisted", "danger")
    next_url = request.args.get("next")
    return redirect(next_url or request.referrer or "/admin/dashboard") 

@app.route("/admin/student/<int:student_id>/deactivate", methods=["POST"])
@login_required(role="admin")
def deactivate_student(student_id):

    student = Student.query.get_or_404(student_id)

    student.is_active = False
    db.session.commit()

    flash("Student has been deactivated.")

    next_url = request.args.get("next")
    return redirect(next_url or "/all/students")

@app.route("/admin/student/<int:student_id>/activate", methods=["POST"])
@login_required(role="admin")
def activate_student(student_id):

    student = Student.query.get_or_404(student_id)

    student.is_active = True
    db.session.commit()

    flash("Student has been reactivated.")

    next_url = request.args.get("next")
    return redirect(next_url or "/all/students")

@app.route("/admin/chart/applications")
@login_required(role="admin")
def application_chart():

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
@login_required(role="admin")
def drive_chart():

    statuses = ["approved", "pending", "rejected"]

    values = []
    labels = []

    for status in statuses:
        count = PlacementDrive.query.filter_by(status=status).count()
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
@login_required(role="admin")
def salary_chart():

    drives = PlacementDrive.query.all()

    ranges = {
        "<5": 0,
        "5-10": 0,
        "10-20": 0,
        "20+": 0
    }

    for drive in drives:
        try:
            salary = float(drive.salary.split()[0])  # handles "10 LPA"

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
    plt.title("Salary Distribution (LPA)")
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
def api_delete_student(id):
    student = Student.query.get_or_404(id)

    db.session.delete(student)
    db.session.commit()

    return jsonify({"message": "Student deleted successfully"})

#----------Now companies--------------

@app.route("/api/companies", methods=["GET"])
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
def api_delete_company(id):
    company = Company.query.get_or_404(id)

    db.session.delete(company)
    db.session.commit()

    return jsonify({"message": "Company deleted"})

#-----------now application apis-----------
@app.route("/api/applications", methods=["GET"])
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
def api_update_application(id):
    app_obj = Application.query.get_or_404(id)
    data = request.get_json()

    app_obj.status = data.get("status", app_obj.status)

    db.session.commit()

    return jsonify({"message": "Application updated"})

@app.route("/api/applications/<int:id>", methods=["DELETE"])
def api_delete_application(id):
    app_obj = Application.query.get_or_404(id)

    db.session.delete(app_obj)
    db.session.commit()

    return jsonify({"message": "Application deleted"})