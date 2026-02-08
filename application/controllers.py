from application.utils import login_required
from flask import Flask, render_template,redirect,request, session, flash
from flask import current_app as app #it refers to the app object created
from .models import * # both resides in same folder
from application.database import db
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")
        role = request.form.get("role")

        if not role:  #if the role is not selected
            flash("Please select a role")
            return redirect("/login")
        
        user = None  #when the role is not selected

        if role == "student":#if the role selected is student
            user = Student.query.filter_by(email=email).first() 

            if not user:
                flash("Student not found")
                return redirect("/login")
            if not user.is_active:
                flash("Student account is deactivated")
                return redirect("/login")
            
        elif role == "company": #if the role selected is company
            user = Company.query.filter_by(email=email).first()
            if not user:
                flash("Company not found")
                return redirect("/login")
            if user.approval_status == "pending":
                flash("Company not approved yet")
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
        if not check_password_hash(user.password, password):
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

@app.route("/logout")
@login_required()
def logout():
    session.clear()
    return redirect("/login")

@app.route("/register/student", methods=["GET", "POST"])
def student_register():
    if request.method== "POST":
        name=request.form.get("name")
        email=request.form.get("email")
        password=request.form.get("password")
        phone=request.form.get("phone")
        branch=request.form.get("branch")
        year=request.form.get("year")
        cgpa=request.form.get("cgpa")

        if not name or not email or not password or not phone or not branch or not year or not cgpa:
            flash("All fields are mandatory")
            return redirect("/register/student")
        
        student_exist = Student.query.filter_by(email=email).first()
        if student_exist:
            flash("Student already registered")
            return redirect("/register/student")
        
        student = Student(name=name, email=email,  password=generate_password_hash(password), phone=phone, branch=branch, year=int(year), cgpa=float(cgpa), is_active=True)
        db.session.add(student)
        db.session.commit()

        flash("Registration completed please login")
        return redirect("/login")
    return render_template("register_student.html")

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

@app.route("/company/dashboard")
@login_required(role="company")
def company_dashboard():
    company_id = session.get("user_id")
    company = Company.query.filter_by(company_id=company_id).first()
    drives = PlacementDrive.query.filter_by(company_id=company_id).all()
    applications = (Application.query.join(PlacementDrive).filter(PlacementDrive.company_id == company_id).all())
    return render_template("company_dash.html", company=company, drives=drives, applications = applications)

@app.route("/student/dashboard")
@login_required(role="student")
def student_dashboard():
    student_id = session.get("user_id")
    student = Student.query.get(student_id)
    approved_drives = PlacementDrive.query.filter_by(status="approved").all()
    applications = Application.query.filter_by(student_id=student_id).all()
    applied_drive_ids = [app.drive_id for app in applications]
    return render_template("student_dash.html", drives=approved_drives, applied_drive_ids=applied_drive_ids, applications = applications, student = student)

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

@app.route("/apply/<int:drive_id>", methods=["POST"])
@login_required(role="student")
def apply_drive(drive_id):
    student_id = session.get("user_id")
    existing_application = Application.query.filter_by(student_id = student_id, drive_id=drive_id).first() #checks if the student had alredy applied
    if existing_application:
        flash("you have already applied for this drive")
        return redirect("/student/dashboard")
    else:
       application = Application(student_id=student_id, drive_id=drive_id).first()
    db.session.add(application)
    db.session.commit()
    flash("Application submitted successfully")
    return redirect("/student/dashboard")

@app.route("/company/create_drive", methods=["GET", "POST"])
@login_required(role="company")
def create_drive():
    company_id = session.get("user_id")

    company = Company.query.get(company_id)

     
    if company.approval_status != "approved":
        flash("Your company is not approved to create placement drives yet.")
        return redirect("/company/dashboard")                                                          #only approved companies can create drives

    if request.method == "POST":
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

@app.route("/company/application/<int:app_id>/shortlist")
@login_required(role="company")
def approve_application(app_id):
    application = Application.query.get(app_id)
    application.status ="Shortlisted"
    db.session.commit()
    flash("Student shortlisted")
    return redirect("?company/dashboard")

@app.route("/company/application/<int:app_id>/reject")
@login_required(role="comapny")
def reject_application(app_id):
    application = Application.query.get(app_id)
    application.status = "Rejected"
    db.session.commit()
    flash("Application rejected")
    return redirect("/comany/dashboard")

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



# @app.route("/student/drive/<int:drive_id>")
# @login_required(role="student")
# def view_all_drive_student(drive_id):
#     drive = PlacementDrive.query.filter_by(status="approved").all()
#     if drive.status != "approved":
#        flash("This drive is not available")
#        return redirect("/student/dashboard")
#     next_url = request.args.get("next")
    
#     return render_template("drive_details_student.html", drive= drive, next_url=next_url)         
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
        

        
        
    

