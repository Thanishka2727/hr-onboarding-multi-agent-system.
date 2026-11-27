export default function EmployeeTable({
  employees,
  isLoading,
  error,
  selectedEmployeeId,
  generatingEmployeeId,
  canGenerateTasks,
  onSelectEmployee,
  onSelectDocuments,
  onGenerateTasks,
}) {
  return (
    <section className="card">
      <div className="card-header table-header">
        <div>
          <h2>Registered Employees</h2>
          <p className="card-subtitle">
            {canGenerateTasks
              ? "Select an employee to view their tasks, documents, or generate an onboarding plan."
              : "Select an employee to view their onboarding tasks."}
          </p>
        </div>
        <span className="count-badge">
          {employees.length} {employees.length === 1 ? "Employee" : "Employees"}
        </span>
      </div>

      {error && (
        <div className="alert alert-error" role="alert">
          {error}
        </div>
      )}

      {isLoading ? (
        <div className="empty-state">Loading employee records...</div>
      ) : employees.length === 0 ? (
        <div className="empty-state">No employees registered yet.</div>
      ) : (
        <div className="table-wrapper">
          <table className="employee-table">
            <thead>
              <tr>
                <th>Employee ID</th>
                <th>Employee Name</th>
                <th>Type</th>
                <th>Department</th>
                <th>Job Role</th>
                <th>Joining Date</th>
                <th>Documents</th>
                <th>Onboarding Actions</th>
              </tr>
            </thead>
            <tbody>
              {employees.map((employee) => {
                const isSelected = selectedEmployeeId === employee.employee_id;
                const isGenerating =
                  generatingEmployeeId === employee.employee_id;
                const approvedCount = employee.approved_documents_count ?? 0;
                const requiredCount = employee.required_documents_count ?? 4;

                return (
                  <tr
                    key={employee.id}
                    className={isSelected ? "row-selected" : ""}
                    onClick={() => onSelectEmployee(employee)}
                  >
                    <td>
                      <span className="id-badge">{employee.employee_id}</span>
                    </td>
                    <td className="employee-name">{employee.employee_name}</td>
                    <td>{employee.employee_type || "Fresher"}</td>
                    <td>
                      <span className="dept-pill">{employee.department}</span>
                    </td>
                    <td>{employee.job_role}</td>
                    <td>{employee.joining_date}</td>
                    <td className="due-date-cell">
                      <span className="doc-count-text">
                        {approvedCount}/{requiredCount} approved
                      </span>
                    </td>
                    <td>
                      <div className="row-actions">
                        <button
                          type="button"
                          className="btn-secondary btn-sm"
                          onClick={(event) => {
                            event.stopPropagation();
                            onSelectEmployee(employee);
                          }}
                        >
                          View Tasks
                        </button>
                        {onSelectDocuments && (
                          <button
                            type="button"
                            className="btn-secondary btn-sm"
                            onClick={(event) => {
                              event.stopPropagation();
                              onSelectDocuments(employee);
                            }}
                          >
                            Documents
                          </button>
                        )}
                        {canGenerateTasks && (
                          <button
                            type="button"
                            className="btn-accent btn-sm"
                            disabled={isGenerating}
                            onClick={(event) => {
                              event.stopPropagation();
                              onGenerateTasks(employee);
                            }}
                          >
                            {isGenerating
                              ? "Generating..."
                              : "Generate Onboarding Tasks"}
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
