# placement-portal-application-mad-1-
This repository contains my daily progress and code for the Modern Application Development 1 project.
## 1. Project Overview
The Placement Management System is a web-based application developed using Flask. It enables students to apply for placement drives, companies to post opportunities, and administrators to manage approvals and users efficiently.

---

## 2. Technologies Used
- Flask (Backend Framework)
- SQLAlchemy (ORM)
- SQLite (Database)
- Jinja2 (Template Engine)
- Bootstrap 5 (Frontend Styling)
- Flask-Login (Authentication and Session Management)
- Chart.js (Frontend Visualization)
- Matplotlib (Backend Analytics)

---

## 3. Running the Application

1. Ensure all required dependencies are installed based on the technologies listed above.

2. Run the application using:
   python app.py

3. Open a browser and navigate to:
   http://127.0.0.1:5000/login

4. From the login page, access the application based on user roles (Student, Company, Admin).

---

## 4. User Roles and Functionalities

### Student
- Register and login
- View available placement drives
- Apply for drives
- Track application status

### Company
- Register and await admin approval
- Create placement drives
- View and manage applications
- Shortlist or reject candidates

### Admin
- manager@user.com(to access the admin dashboard) and the password is "1234" choose you role as admin.
- Approve or reject companies
- Approve or reject placement drives
- Manage students and applications
- Activate/deactivate students
- Blacklist companies

---

## 5. API Endpoints

### Student APIs
- GET /api/students
- GET /api/students/<id>
- POST /api/students
- PUT /api/students/<id>
- DELETE /api/students/<id>

### Company APIs
- GET /api/companies
- GET /api/companies/<id>
- POST /api/companies
- PUT /api/companies/<id>
- DELETE /api/companies/<id>

### Application APIs
- GET /api/applications
- GET /api/applications/<id>
- POST /api/applications
- PUT /api/applications/<id>
- DELETE /api/applications/<id>

### Analytics APIs
- GET /api/student/chart
- GET /api/company/chart

Note: API endpoints are protected and require authentication and these endpoints are not integrated with frontend..

---

## 6. Project Structure

app.py – Application entry point  
models.py – Database models  
controllers.py – Routes and API logic  
templates/ – HTML templates  
static/ – CSS and others

---

## 7. Errors Encountered and Solutions

### 1. Unauthorized API Access
API endpoints initially returned the login page instead of JSON responses.  
This occurred because endpoints were protected using Flask-Login.  
Resolved by ensuring that requests were made with an authenticated session.

---

### 2. Session Cookie Issues in API Testing
While testing APIs using external tools, requests failed due to missing session cookies.  
Resolved by understanding session-based authentication and including cookies in requests.

---

### 3. Duplicate Applications
Students were able to apply multiple times to the same placement drive.  
Resolved by adding a unique constraint on (student_id, drive_id) in the Application table.

---

### 4. Duplicate Placement Records
Students could be marked as placed multiple times for the same drive.  
Resolved by adding a unique constraint in the Placement table.

---

### 5. Input Validation Errors
Invalid inputs such as incorrect phone numbers and CGPA values were accepted.  
Resolved by implementing validation checks before storing data.

---

### 6. Weak Password Handling
Initially passwords were stored as plain text.  
Resolved by implementing password hashing using werkzeug.security.

---

### 7. File Upload Issues
Uploaded files had inconsistent naming and unsupported formats.  
Resolved by restricting uploads to PDF format and using secure_filename.

---

### 8. File Overwriting Problem
Multiple uploads caused files to overwrite each other.  
Resolved by renaming files using unique identifiers (student_id).

---

### 9. Resume Access Control
Users could access other students' resumes without restriction.  
Resolved by implementing role-based access control checks.

---

### 10. Incorrect Dashboard Data
Dashboard values were not updating correctly after operations.  
Resolved by re-querying the database dynamically instead of using cached values.

---

### 11. Filtering Logic Errors
Expired placement drives were still visible.  
Resolved by adding deadline-based filtering using the current date.

---

### 12. Active/Inactive Status Handling
Inactive students were still able to log in.  
Resolved by checking the is_active flag during authentication.

---

### 13. Company Approval Flow Issues
Unapproved companies were able to access features.  
Resolved by enforcing approval checks before allowing dashboard access.

---

### 14. Blacklisted Company Access
Blacklisted companies were still able to log in.  
Resolved by adding blacklist checks during login.

---

### 15. Incorrect Query Joins
Application queries initially returned incorrect results.  
Resolved by properly using joins between Application, Student, and PlacementDrive tables.

---

### 16. Chart Rendering Issues
Charts were not displaying accurate data.  
Resolved by creating dedicated API endpoints to provide structured JSON data.

---

### 17. Matplotlib Rendering Errors
Matplotlib charts were not rendering in the browser.  
Resolved by using an in-memory buffer (BytesIO) and sending images via Flask.

---

### 18. Date Parsing Errors
Application deadlines caused errors due to incorrect date formats.  
Resolved by converting string inputs into datetime objects using strptime.

---

### 19. Role-Based Access Control Issues
Users were able to access routes not intended for their role.  
Resolved by adding role checks in each route.

---

### 20. Missing Form Fields
Forms submitted incomplete data, causing crashes.  
Resolved by validating required fields before processing.

---

### 21. Search and Filter Bugs
Search and filter functionality returned inconsistent results.  
Resolved by applying filters dynamically to SQLAlchemy queries.

---

### 22. Status Update Issues
Application status changes were not reflected immediately.  
Resolved by committing database changes and reloading data.

---

### 23. URL Navigation Issues
Back navigation sometimes led to incorrect pages.  
Resolved by implementing next_url handling in routes.

---

### 24. Flash Message Visibility
Flash messages were not displayed in templates.  
Resolved by integrating get_flashed_messages in the UI.

---

### 25. API and UI Separation Confusion
Initial confusion between server-rendered routes and API endpoints.  
Resolved by structuring APIs under /api and returning JSON responses.

---

## 9. Video Demonstration
(Add your Google Drive link here with public access)



