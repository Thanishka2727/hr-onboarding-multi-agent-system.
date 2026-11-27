"""Centralized, rule-based onboarding task templates and department mappings.

Each template defines:
- task_title: Short title of the onboarding task
- description: Actionable details for the responsible team
- assigned_department: Department responsible for executing the task
  (independent of the new employee's own department)
- due_offset_days: Days relative to the employee's joining_date
"""

from typing import TypedDict


class TaskTemplate(TypedDict):
    task_title: str
    description: str
    assigned_department: str
    due_offset_days: int


# Baseline tasks assigned across IT and HR for every new hire.
COMMON_ONBOARDING_TASKS: list[TaskTemplate] = [
    {
        "task_title": "Create company email",
        "description": "Provision official corporate email account and initial login credentials.",
        "assigned_department": "IT",
        "due_offset_days": 0,
    },
    {
        "task_title": "Configure laptop",
        "description": "Prepare workstation with OS updates, security software, and VPN access.",
        "assigned_department": "IT",
        "due_offset_days": 0,
    },
    {
        "task_title": "Generate employee ID card",
        "description": "Print employee badge and activate office building access permissions.",
        "assigned_department": "HR",
        "due_offset_days": 1,
    },
    {
        "task_title": "Explain company policies",
        "description": "Conduct HR orientation covering handbook, leave policy, and code of conduct.",
        "assigned_department": "HR",
        "due_offset_days": 2,
    },
]


# Role-specific templates keyed by canonical role name.
ROLE_TEMPLATES: dict[str, list[TaskTemplate]] = {
    "software_developer": [
        {
            "task_title": "Provide GitHub access",
            "description": "Grant access to organization repositories, CI/CD pipelines, and issue tracker.",
            "assigned_department": "Engineering",
            "due_offset_days": 1,
        },
        {
            "task_title": "Assign technical mentor",
            "description": "Pair the new developer with a senior engineer for codebase walkthroughs.",
            "assigned_department": "Engineering",
            "due_offset_days": 2,
        },
        {
            "task_title": "Enroll in payroll and tax setup",
            "description": "Collect bank details and tax declarations for monthly salary processing.",
            "assigned_department": "Finance",
            "due_offset_days": 3,
        },
    ],
    "data_analyst": [
        {
            "task_title": "Provision analytics database access",
            "description": "Configure read-only credentials for the data warehouse and BI dashboards.",
            "assigned_department": "IT",
            "due_offset_days": 1,
        },
        {
            "task_title": "Schedule data schema walkthrough",
            "description": "Review core reporting tables, KPI definitions, and ETL schedules.",
            "assigned_department": "Engineering",
            "due_offset_days": 3,
        },
        {
            "task_title": "Align on quarterly KPI reporting",
            "description": "Introduce stakeholder reporting cadence and product metrics priorities.",
            "assigned_department": "Product",
            "due_offset_days": 5,
        },
    ],
    "product_manager": [
        {
            "task_title": "Grant roadmap and Jira access",
            "description": "Provide admin permissions for product backlogs, PRDs, and sprint boards.",
            "assigned_department": "Product",
            "due_offset_days": 1,
        },
        {
            "task_title": "Share design prototypes and Figma workspace",
            "description": "Add to active product design files and UX research repository.",
            "assigned_department": "Design",
            "due_offset_days": 2,
        },
        {
            "task_title": "Schedule engineering sync",
            "description": "Set up introductory architecture and release-cycle briefing with tech leads.",
            "assigned_department": "Engineering",
            "due_offset_days": 4,
        },
    ],
    "ui_ux_designer": [
        {
            "task_title": "Activate Figma and Adobe Creative licenses",
            "description": "Assign design tool seats and install approved brand font packages.",
            "assigned_department": "IT",
            "due_offset_days": 0,
        },
        {
            "task_title": "Walk through company design system",
            "description": "Review component library, accessibility standards, and UX guidelines.",
            "assigned_department": "Design",
            "due_offset_days": 2,
        },
        {
            "task_title": "Introduce frontend handoff workflow",
            "description": "Align on design token exports and UI review process with developers.",
            "assigned_department": "Engineering",
            "due_offset_days": 4,
        },
    ],
    "hr_specialist": [
        {
            "task_title": "Enable HRIS and ATS portal access",
            "description": "Provision secure access to employee records and recruitment tracking tools.",
            "assigned_department": "IT",
            "due_offset_days": 1,
        },
        {
            "task_title": "Review recruitment and onboarding SOPs",
            "description": "Walk through hiring workflows, compliance checklists, and employee files.",
            "assigned_department": "Human Resources",
            "due_offset_days": 2,
        },
        {
            "task_title": "Coordinate payroll compliance briefing",
            "description": "Align on benefits administration, reimbursements, and payroll cutoffs.",
            "assigned_department": "Finance",
            "due_offset_days": 4,
        },
    ],
    "financial_analyst": [
        {
            "task_title": "Configure ERP and accounting software access",
            "description": "Set up role-based permissions for financial ledgers and reporting tools.",
            "assigned_department": "IT",
            "due_offset_days": 1,
        },
        {
            "task_title": "Review chart of accounts and audit controls",
            "description": "Share budgeting templates, approval workflows, and compliance policies.",
            "assigned_department": "Finance",
            "due_offset_days": 2,
        },
        {
            "task_title": "Introduce department budget owners",
            "description": "Schedule intro calls with Operations and HR budget stakeholders.",
            "assigned_department": "Operations",
            "due_offset_days": 5,
        },
    ],
    "marketing_specialist": [
        {
            "task_title": "Provision CMS and analytics dashboards",
            "description": "Grant access to marketing automation, SEO, and campaign tracking platforms.",
            "assigned_department": "IT",
            "due_offset_days": 1,
        },
        {
            "task_title": "Share brand guidelines and campaign calendar",
            "description": "Review tone of voice, visual assets, and upcoming product launches.",
            "assigned_department": "Marketing",
            "due_offset_days": 2,
        },
        {
            "task_title": "Align on creative asset requests",
            "description": "Explain how to collaborate with the Design team on campaign visuals.",
            "assigned_department": "Design",
            "due_offset_days": 4,
        },
    ],
    "operations_coordinator": [
        {
            "task_title": "Grant vendor and facilities portal access",
            "description": "Configure logins for procurement, inventory, and ticket management.",
            "assigned_department": "IT",
            "due_offset_days": 1,
        },
        {
            "task_title": "Walk through standard operating procedures",
            "description": "Review daily operations checklists, SLA targets, and escalation paths.",
            "assigned_department": "Operations",
            "due_offset_days": 2,
        },
        {
            "task_title": "Explain vendor invoice approval flow",
            "description": "Review purchase order limits and expense sign-off rules.",
            "assigned_department": "Finance",
            "due_offset_days": 4,
        },
    ],
}


# Keyword aliases to match variations of job role titles cleanly.
ROLE_KEYWORD_MAP: list[tuple[tuple[str, ...], str]] = [
    (("software", "developer", "programmer", "backend", "frontend", "full stack", "fullstack", "devops", "qa", "sde"), "software_developer"),
    (("data analyst", "data scientist", "business analyst", "analytics"), "data_analyst"),
    (("product manager", "product owner", "apm"), "product_manager"),
    (("designer", "ui", "ux", "graphic"), "ui_ux_designer"),
    (("hr", "human resource", "recruiter", "talent"), "hr_specialist"),
    (("finance", "financial", "accountant", "audit"), "financial_analyst"),
    (("marketing", "seo", "growth", "content", "social media"), "marketing_specialist"),
    (("operations", "logistics", "admin", "facilities"), "operations_coordinator"),
]


# Fallback templates when a job role does not match a specific role template.
DEPARTMENT_FALLBACK_TASKS: dict[str, list[TaskTemplate]] = {
    "Engineering": ROLE_TEMPLATES["software_developer"],
    "Product": ROLE_TEMPLATES["product_manager"],
    "Design": ROLE_TEMPLATES["ui_ux_designer"],
    "Human Resources": ROLE_TEMPLATES["hr_specialist"],
    "Finance": ROLE_TEMPLATES["financial_analyst"],
    "Marketing": ROLE_TEMPLATES["marketing_specialist"],
    "Operations": ROLE_TEMPLATES["operations_coordinator"],
}


GENERIC_FALLBACK_TASKS: list[TaskTemplate] = [
    {
        "task_title": "Schedule department team introduction",
        "description": "Meet team members, manager, and review first-week onboarding goals.",
        "assigned_department": "HR",
        "due_offset_days": 2,
    },
    {
        "task_title": "Complete payroll and compliance paperwork",
        "description": "Submit tax forms and banking details for payroll activation.",
        "assigned_department": "Finance",
        "due_offset_days": 3,
    },
]
