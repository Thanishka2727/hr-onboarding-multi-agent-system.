import { useState } from "react";

const DEPARTMENTS = [
  "Engineering",
  "Product",
  "Design",
  "Human Resources",
  "Finance",
  "Marketing",
  "Operations",
];

const INITIAL_FORM = {
  employee_name: "",
  employee_id: "",
  department: "",
  job_role: "",
  joining_date: "",
  employee_type: "Fresher",
};

const EMPLOYEE_ID_REGEX = /^[A-Za-z0-9_-]+$/;

function validateForm(values) {
  const errors = {};

  const name = values.employee_name.trim();
  if (!name) {
    errors.employee_name = "Employee name is required.";
  } else if (name.length < 2) {
    errors.employee_name = "Employee name must be at least 2 characters.";
  }

  const empId = values.employee_id.trim();
  if (!empId) {
    errors.employee_id = "Employee ID is required.";
  } else if (empId.length < 2) {
    errors.employee_id = "Employee ID must be at least 2 characters.";
  } else if (!EMPLOYEE_ID_REGEX.test(empId)) {
    errors.employee_id =
      "Use only letters, numbers, hyphens (-), or underscores (_).";
  }

  if (!values.department.trim()) {
    errors.department = "Please select a department.";
  }

  const role = values.job_role.trim();
  if (!role) {
    errors.job_role = "Job role is required.";
  } else if (role.length < 2) {
    errors.job_role = "Job role must be at least 2 characters.";
  }

  if (!values.joining_date) {
    errors.joining_date = "Joining date is required.";
  }

  return errors;
}

export default function EmployeeForm({ onCreateEmployee }) {
  const [formData, setFormData] = useState(INITIAL_FORM);
  const [fieldErrors, setFieldErrors] = useState({});
  const [submitError, setSubmitError] = useState("");
  const [successMessage, setSuccessMessage] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  function handleChange(event) {
    const { name, value } = event.target;
    setFormData((prev) => ({ ...prev, [name]: value }));

    if (fieldErrors[name]) {
      setFieldErrors((prev) => {
        const updated = { ...prev };
        delete updated[name];
        return updated;
      });
    }
    if (submitError) setSubmitError("");
    if (successMessage) setSuccessMessage("");
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setSubmitError("");
    setSuccessMessage("");

    const errors = validateForm(formData);
    if (Object.keys(errors).length > 0) {
      setFieldErrors(errors);
      return;
    }

    setIsSubmitting(true);
    try {
      const created = await onCreateEmployee({
        employee_name: formData.employee_name.trim(),
        employee_id: formData.employee_id.trim().toUpperCase(),
        department: formData.department.trim(),
        job_role: formData.job_role.trim(),
        joining_date: formData.joining_date,
        employee_type: formData.employee_type,
      });

      setFormData(INITIAL_FORM);
      setFieldErrors({});
      setSuccessMessage(
        `Registered ${created.employee_name} (${created.employee_id}) successfully.`
      );
    } catch (error) {
      setSubmitError(error.message || "Unable to save employee profile.");
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <section className="card">
      <div className="card-header">
        <h2>Register New Employee</h2>
        <p className="card-subtitle">
          Enter employee details to create an onboarding profile.
        </p>
      </div>

      {submitError && (
        <div className="alert alert-error" role="alert">
          {submitError}
        </div>
      )}

      {successMessage && (
        <div className="alert alert-success" role="status">
          {successMessage}
        </div>
      )}

      <form className="employee-form" onSubmit={handleSubmit} noValidate>
        <div className="form-group">
          <label htmlFor="employee_name">Employee Name</label>
          <input
            id="employee_name"
            name="employee_name"
            type="text"
            placeholder="e.g. Aarav Sharma"
            value={formData.employee_name}
            onChange={handleChange}
            disabled={isSubmitting}
          />
          {fieldErrors.employee_name && (
            <span className="field-error">{fieldErrors.employee_name}</span>
          )}
        </div>

        <div className="form-group">
          <label htmlFor="employee_id">Employee ID</label>
          <input
            id="employee_id"
            name="employee_id"
            type="text"
            placeholder="e.g. EMP-1001"
            value={formData.employee_id}
            onChange={handleChange}
            disabled={isSubmitting}
          />
          {fieldErrors.employee_id && (
            <span className="field-error">{fieldErrors.employee_id}</span>
          )}
        </div>

        <div className="form-group">
          <label htmlFor="department">Department</label>
          <select
            id="department"
            name="department"
            value={formData.department}
            onChange={handleChange}
            disabled={isSubmitting}
          >
            <option value="">Select department</option>
            {DEPARTMENTS.map((dept) => (
              <option key={dept} value={dept}>
                {dept}
              </option>
            ))}
          </select>
          {fieldErrors.department && (
            <span className="field-error">{fieldErrors.department}</span>
          )}
        </div>

        <div className="form-group">
          <label htmlFor="job_role">Job Role</label>
          <input
            id="job_role"
            name="job_role"
            type="text"
            placeholder="e.g. Software Engineer"
            value={formData.job_role}
            onChange={handleChange}
            disabled={isSubmitting}
          />
          {fieldErrors.job_role && (
            <span className="field-error">{fieldErrors.job_role}</span>
          )}
        </div>

        <div className="form-group">
          <label htmlFor="joining_date">Joining Date</label>
          <input
            id="joining_date"
            name="joining_date"
            type="date"
            value={formData.joining_date}
            onChange={handleChange}
            disabled={isSubmitting}
          />
          {fieldErrors.joining_date && (
            <span className="field-error">{fieldErrors.joining_date}</span>
          )}
        </div>

        <div className="form-group">
          <label htmlFor="employee_type">Employee Type</label>
          <select
            id="employee_type"
            name="employee_type"
            value={formData.employee_type}
            onChange={handleChange}
            disabled={isSubmitting}
          >
            <option value="Fresher">Fresher</option>
            <option value="Experienced">Experienced</option>
          </select>
        </div>

        <button className="btn-primary" type="submit" disabled={isSubmitting}>
          {isSubmitting ? "Saving Profile..." : "Create Employee Profile"}
        </button>
      </form>
    </section>
  );
}
