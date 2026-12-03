"""Human-readable labels and routing guidance. No diagnosis or hiring decisions."""

DOMAINS = {
    "hospital": {
        "name": "Hospital queries", "short": "Hospital", "icon": "medical",
        "description": "Route appointments, bills, reports, medicines, and hospital services.",
        "examples": ["I want to book a doctor appointment for Monday.", "Where can I download my blood test report?"],
        "labels": {
            "appointment": {"name": "Appointments", "action": "Route to the appointment desk.", "reply": "This looks like an appointment request. Share the hospital or clinic, the department if you know it, and your preferred date. The booking desk can confirm available slots. I cannot book a slot or see live availability."},
            "billing": {"name": "Billing & insurance", "action": "Route to the billing or insurance desk.", "reply": "This belongs with the billing or insurance desk. Ask for an itemized bill and share your invoice reference with the hospital through its official channel. The hospital or insurer must confirm costs, coverage, and payment status."},
            "reports": {"name": "Lab reports", "action": "Route to the laboratory or records desk.", "reply": "This looks like a lab-report or medical-record request. Contact the hospital's lab or records desk with your report reference. I can route the query, but I cannot retrieve your report or interpret it as a diagnosis."},
            "pharmacy": {"name": "Pharmacy", "action": "Route to the hospital pharmacy.", "reply": "This looks like a pharmacy query. The pharmacist can confirm medicine availability and explain an existing prescription. For doses, substitutions, or treatment changes, speak to a qualified clinician or pharmacist."},
            "services": {"name": "Hospital services", "action": "Route to the hospital help desk.", "reply": "This looks like a hospital-service query. The help desk can confirm visiting hours, ward locations, discharge procedures, and available facilities. Share the hospital name and the service you need."},
            "emergency": {"name": "Possible emergency", "action": "Request urgent human assistance.", "reply": "Your message may describe an emergency. Contact local emergency services or the nearest hospital immediately if someone is in immediate danger. This chatbot only routes queries; it cannot diagnose symptoms or determine medical urgency reliably."},
        },
    },
    "student": {
        "name": "Student support", "short": "Student", "icon": "graduation",
        "description": "Understand study, assignment, exam, attendance, and career requests.",
        "examples": ["Explain BFS and DFS in simple words for my exam.", "I need help planning my Python assignment."],
        "labels": {
            "study": {"name": "Study help", "action": "Offer an explanation or study plan.", "reply": "This looks like a study-help request. Tell me the topic, your semester, and whether you want a simple explanation, worked example, or viva questions. For an exam answer, include the marks and syllabus scope."},
            "assignment": {"name": "Assignments & projects", "action": "Organize the task into practical steps.", "reply": "This looks like an assignment or project request. Share the question, required format, deadline, and what you have completed. A useful next step is to split it into requirements, implementation, checking, and submission."},
            "exams": {"name": "Exams & results", "action": "Route official details to the examination office.", "reply": "This looks like an exam or results query. Share the subject and exam type for preparation help. For timetables, grades, revaluation, or official results, use your university portal or examination office; I do not have live university records."},
            "attendance": {"name": "Attendance & leave", "action": "Route to the faculty or student office.", "reply": "This concerns attendance or leave. Check the recorded dates and contact your faculty or student office with the relevant details. Avoid assuming an attendance requirement without checking your institution's current rules."},
            "career": {"name": "Career & skills", "action": "Identify a practical skills or internship plan.", "reply": "This looks like a career or skills request. Share your current skills, interests, and target role. A practical plan includes one focused skill, a small portfolio project, and a list of internships to research. I do not have live job listings in local mode."},
        },
    },
    "email": {
        "name": "Email priority", "short": "Email", "icon": "mail",
        "description": "Suggest a priority from urgency, impact, and message content.",
        "examples": ["Urgent: production is down and customers cannot log in. Please respond immediately.", "Monthly newsletter: new articles and community updates."],
        "labels": {
            "critical": {"name": "Critical", "action": "Review immediately and confirm the reported impact.", "reply": "This message appears critical because it describes an immediate operational or safety impact. Review it immediately, verify the sender and incident through an established channel, and involve the responsible team. A priority label is not proof the message is authentic."},
            "high": {"name": "High priority", "action": "Review soon and check the deadline.", "reply": "This message appears high priority. Check the deadline and the requested action, then acknowledge it and plan a response. Confirm the sender before opening links, sharing information, or making a payment."},
            "normal": {"name": "Normal priority", "action": "Handle in your normal response queue.", "reply": "This looks like a routine work or coordination email. Handle it in your normal queue, confirm the owner of any requested task, and set a follow-up if a reply is needed."},
            "low": {"name": "Low priority", "action": "Read when convenient or archive.", "reply": "This looks informational or promotional, with no clear immediate action. Read it when convenient, archive it, or unsubscribe through a trusted channel if you no longer need it."},
            "spam": {"name": "Possible spam", "action": "Check authenticity before interacting.", "reply": "This message has wording associated with spam or suspicious offers. Do not treat this as a confirmed fraud finding. Check the sender independently and avoid unknown links, attachments, or requests for credentials."},
        },
    },
    "resume": {
        "name": "Resume roles", "short": "Resume", "icon": "briefcase",
        "description": "Suggest role families from explicitly mentioned skills and projects.",
        "examples": ["Resume: Python, pandas, SQL, Power BI; built sales dashboards and analyzed business data.", "Resume: Flask, Django, PostgreSQL, REST APIs, Docker and backend development."],
        "labels": {
            "ml": {"name": "ML / AI engineering", "action": "Explore roles that use machine learning skills.", "reply": "The profile has signals for ML or AI engineering. Highlight your modeling projects, evaluation methods, data preprocessing, and deployment work. The result describes skill overlap, not job eligibility or a hiring recommendation."},
            "data": {"name": "Data analytics", "action": "Explore analyst roles and compare real job requirements.", "reply": "The profile has signals for data analytics. Highlight SQL, spreadsheets or BI tools, exploratory analysis, and the business question your dashboards answered. This is a skill-based role suggestion, not a verified assessment of experience."},
            "backend": {"name": "Backend development", "action": "Explore server, database, and API roles.", "reply": "The profile has signals for backend development. Highlight API design, databases, validation, testing, and deployment. Compare your actual project work against the requirements in the job description."},
            "frontend": {"name": "Frontend development", "action": "Explore interface and web frontend roles.", "reply": "The profile has signals for frontend development. Highlight responsive interfaces, accessibility, component design, and the usability of your projects. A portfolio can demonstrate these skills more clearly than a list of technologies alone."},
            "security": {"name": "Cybersecurity", "action": "Explore security roles suited to the stated skills.", "reply": "The profile has signals for cybersecurity. Highlight authorized lab work, defensive tools, findings, and practical remediation. This tool does not verify certificates or decide whether someone should be hired."},
            "fullstack": {"name": "Full-stack development", "action": "Explore roles that combine frontend and backend work.", "reply": "The profile contains both interface and server-side signals. Show an end-to-end project, including the UI, APIs, data storage, tests, and deployment. The role label remains a suggestion for human review."},
            "general": {"name": "General / early-career", "action": "Add skills, projects, and a target job description.", "reply": "There is not yet a clear specialist role in this profile. Add the technologies you used, specific projects, your responsibilities, and a target job description. I assess text evidence, not age, gender, nationality, or other personal characteristics."},
        },
    },
    "college": {
        "name": "College queries", "short": "College", "icon": "building",
        "description": "Route admissions, fees, courses, placements, and campus questions.",
        "examples": ["What documents are needed for college admission to BTech?", "Where can I find details about hostel rooms and campus facilities?"],
        "labels": {
            "admissions": {"name": "Admissions", "action": "Route to the admissions office.", "reply": "This is an admissions query. Share the college, program, entry year, and entrance route. The admissions office or official prospectus must confirm eligibility, deadlines, documents, and current cutoffs."},
            "fees": {"name": "Fees & scholarships", "action": "Route to accounts or the scholarship office.", "reply": "This is a fees or scholarship query. Ask for the official fee breakdown, payment dates, refund policy, and scholarship criteria. Current amounts and eligibility must be confirmed by the institution."},
            "courses": {"name": "Courses & curriculum", "action": "Route to the academic department.", "reply": "This concerns courses or curriculum. Share the college, program, and semester. Compare the official syllabus, electives, practical work, and program requirements before making a course choice."},
            "placements": {"name": "Placements", "action": "Route to the placement cell.", "reply": "This is a placement query. Ask the placement cell for the latest program-specific report, participating recruiters, eligibility criteria, and internship opportunities. This app cannot verify placement claims or predict a job offer."},
            "campus": {"name": "Campus & hostel", "action": "Route to campus administration or the hostel office.", "reply": "This concerns campus or hostel facilities. Ask the relevant office about accommodation, availability, transport, library access, and facility rules. I do not have live accommodation or campus records."},
        },
    },
}


def public_catalog():
    return [{"id": key, **{k: v for k, v in value.items() if k != "labels"},
             "labels": [{"id": k, "name": v["name"]} for k, v in value["labels"].items()]}
            for key, value in DOMAINS.items()]
