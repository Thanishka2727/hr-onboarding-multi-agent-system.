import { useCallback, useEffect, useState } from "react";
import { fetchCurrentUser, loginUser } from "./api/auth";
import {
  clearStoredToken,
  getStoredToken,
  setStoredToken,
  setUnauthorizedHandler,
} from "./api/client";
import {
  fetchEmployeeDocuments,
  openDocumentFile,
  reviewEmployeeDocument,
  uploadEmployeeDocument,
} from "./api/documents";
import { createEmployee, fetchEmployees } from "./api/employees";
import {
  fetchAlerts,
  fetchAuditLogs,
  fetchRiskReport,
  runMonitoringCheck,
} from "./api/monitoring";
import {
  fetchDepartmentTasks,
  fetchEmployeeProgress,
  fetchEmployeeTasks,
  generateEmployeeTasks,
  updateTaskStatus,
} from "./api/tasks";
import AtRiskPanel from "./components/AtRiskPanel";
import AuditLogPanel from "./components/AuditLogPanel";
import DepartmentTasksPanel from "./components/DepartmentTasksPanel";
import DocumentsPanel from "./components/DocumentsPanel";
import EmployeeForm from "./components/EmployeeForm";
import EmployeeTable from "./components/EmployeeTable";
import LoginPage from "./components/LoginPage";
import OnboardingTasksSection from "./components/OnboardingTasksSection";
import "./App.css";

export default function App() {
  const [currentUser, setCurrentUser] = useState(null);
  const [authChecking, setAuthChecking] = useState(Boolean(getStoredToken()));
  const [sessionMessage, setSessionMessage] = useState("");

  // HR employee & task state
  const [employees, setEmployees] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [loadError, setLoadError] = useState("");
  const [selectedEmployee, setSelectedEmployee] = useState(null);
  const [tasks, setTasks] = useState([]);
  const [progress, setProgress] = useState(null);
  const [tasksLoading, setTasksLoading] = useState(false);
  const [tasksError, setTasksError] = useState("");
  const [taskNotice, setTaskNotice] = useState(null);
  const [generatingEmployeeId, setGeneratingEmployeeId] = useState("");
  const [updatingTaskId, setUpdatingTaskId] = useState(null);

  // Documents state (used by Employee "My Documents" and HR "Employee Documents")
  const [documentsEmployee, setDocumentsEmployee] = useState(null);
  const [documents, setDocuments] = useState([]);
  const [documentsLoading, setDocumentsLoading] = useState(false);
  const [documentsError, setDocumentsError] = useState("");
  const [documentsNotice, setDocumentsNotice] = useState(null);
  const [uploadingDocType, setUploadingDocType] = useState("");
  const [reviewingDocId, setReviewingDocId] = useState(null);

  // HR monitoring & audit log state
  const [risks, setRisks] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [monitoringLoading, setMonitoringLoading] = useState(false);
  const [monitoringError, setMonitoringError] = useState("");
  const [isRunningCheck, setIsRunningCheck] = useState(false);
  const [checkNotice, setCheckNotice] = useState("");
  const [auditLogs, setAuditLogs] = useState([]);
  const [auditLoading, setAuditLoading] = useState(false);
  const [auditError, setAuditError] = useState("");

  // IT / Finance / Manager department task queue state
  const [deptTasks, setDeptTasks] = useState([]);
  const [deptTasksLoading, setDeptTasksLoading] = useState(false);
  const [deptTasksError, setDeptTasksError] = useState("");
  const [deptNotice, setDeptNotice] = useState(null);

  const resetWorkspaceState = useCallback(() => {
    setEmployees([]);
    setLoadError("");
    setSelectedEmployee(null);
    setTasks([]);
    setProgress(null);
    setTasksError("");
    setTaskNotice(null);
    setGeneratingEmployeeId("");
    setUpdatingTaskId(null);
    setDocumentsEmployee(null);
    setDocuments([]);
    setDocumentsError("");
    setDocumentsNotice(null);
    setUploadingDocType("");
    setReviewingDocId(null);
    setRisks([]);
    setAlerts([]);
    setMonitoringError("");
    setCheckNotice("");
    setAuditLogs([]);
    setAuditError("");
    setDeptTasks([]);
    setDeptTasksError("");
    setDeptNotice(null);
  }, []);

  const handleUnauthorized = useCallback(() => {
    clearStoredToken();
    setCurrentUser(null);
    resetWorkspaceState();
    setSessionMessage("Session expired or unauthorized. Please sign in again.");
  }, [resetWorkspaceState]);

  useEffect(() => {
    setUnauthorizedHandler(handleUnauthorized);
    return () => setUnauthorizedHandler(null);
  }, [handleUnauthorized]);

  useEffect(() => {
    async function restoreSession() {
      const token = getStoredToken();
      if (!token) {
        setAuthChecking(false);
        return;
      }

      try {
        const user = await fetchCurrentUser();
        setCurrentUser(user);
        setSessionMessage("");
      } catch {
        clearStoredToken();
        setCurrentUser(null);
      } finally {
        setAuthChecking(false);
      }
    }

    restoreSession();
  }, []);

  const refreshEmployeesList = useCallback(async () => {
    const data = await fetchEmployees();
    setEmployees(data);
    return data;
  }, []);

  const loadHrMonitoringAndAudit = useCallback(async () => {
    setMonitoringLoading(true);
    setAuditLoading(true);
    setMonitoringError("");
    setAuditError("");

    const [risksRes, alertsRes, auditRes] = await Promise.allSettled([
      fetchRiskReport(),
      fetchAlerts(),
      fetchAuditLogs(20),
    ]);

    if (risksRes.status === "fulfilled") {
      setRisks(risksRes.value);
    } else {
      setMonitoringError(risksRes.reason?.message || "Failed to load risk report.");
    }

    if (alertsRes.status === "fulfilled") {
      setAlerts(alertsRes.value);
    }

    if (auditRes.status === "fulfilled") {
      setAuditLogs(auditRes.value);
    } else {
      setAuditError(auditRes.reason?.message || "Failed to load audit log.");
    }

    setMonitoringLoading(false);
    setAuditLoading(false);
  }, []);

  const loadTasksForEmployee = useCallback(async (employee) => {
    setTasksLoading(true);
    setTasksError("");
    try {
      const data = await fetchEmployeeTasks(employee.employee_id);
      setTasks(data);
    } catch (error) {
      setTasks([]);
      setTasksError(
        error.status === 403
          ? "Not allowed"
          : error.message || "Failed to load onboarding tasks."
      );
    } finally {
      setTasksLoading(false);
    }
  }, []);

  const loadDocumentsForEmployee = useCallback(async (employee) => {
    setDocumentsLoading(true);
    setDocumentsError("");
    try {
      const data = await fetchEmployeeDocuments(employee.employee_id);
      setDocuments(data);
    } catch (error) {
      setDocuments([]);
      setDocumentsError(
        error.status === 403
          ? "Not allowed"
          : error.message || "Failed to load documents."
      );
    } finally {
      setDocumentsLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!currentUser) return;

    async function loadRoleDashboard() {
      if (currentUser.role === "HR") {
        setIsLoading(true);
        setLoadError("");
        try {
          await refreshEmployeesList();
        } catch (error) {
          setEmployees([]);
          setLoadError(
            error.status === 403
              ? "Not allowed"
              : error.message || "Could not connect to the backend API."
          );
        } finally {
          setIsLoading(false);
        }
        await loadHrMonitoringAndAudit();
        return;
      }

      if (
        currentUser.role === "IT" ||
        currentUser.role === "Finance" ||
        currentUser.role === "Manager"
      ) {
        setDeptTasksLoading(true);
        setDeptTasksError("");
        try {
          const deptFilter =
            currentUser.role === "IT" || currentUser.role === "Finance"
              ? currentUser.role
              : undefined;
          const data = await fetchDepartmentTasks(deptFilter);
          setDeptTasks(data);
        } catch (error) {
          setDeptTasks([]);
          setDeptTasksError(
            error.status === 403
              ? "Not allowed"
              : error.message || "Failed to load department tasks."
          );
        } finally {
          setDeptTasksLoading(false);
        }
        return;
      }

      if (currentUser.role === "Employee") {
        if (!currentUser.employee_id) {
          setTasksError("No employee profile is linked to this account.");
          return;
        }
        const selfEmployee = {
          employee_id: currentUser.employee_id,
          employee_name: currentUser.name,
          department: "My Onboarding",
          job_role: "Employee",
        };
        setSelectedEmployee(selfEmployee);
        setDocumentsEmployee(selfEmployee);
        setTasksLoading(true);
        setDocumentsLoading(true);
        setTasksError("");
        setDocumentsError("");
        try {
          const [taskList, progressData, docList] = await Promise.all([
            fetchEmployeeTasks(currentUser.employee_id),
            fetchEmployeeProgress(currentUser.employee_id),
            fetchEmployeeDocuments(currentUser.employee_id),
          ]);
          setTasks(taskList);
          setProgress(progressData);
          setDocuments(docList);
        } catch (error) {
          setTasksError(
            error.status === 403
              ? "Not allowed"
              : error.message || "Failed to load onboarding data."
          );
        } finally {
          setTasksLoading(false);
          setDocumentsLoading(false);
        }
      }
    }

    loadRoleDashboard();
  }, [currentUser, loadHrMonitoringAndAudit, refreshEmployeesList]);

  async function handleLogin(email, password) {
    const data = await loginUser(email, password);
    setStoredToken(data.access_token);
    setSessionMessage("");
    resetWorkspaceState();
    setCurrentUser({
      name: data.name,
      email: data.email,
      role: data.role,
      employee_id: data.employee_id ?? null,
    });
  }

  function handleLogout() {
    clearStoredToken();
    setCurrentUser(null);
    resetWorkspaceState();
    setSessionMessage("");
  }

  async function handleCreateEmployee(newEmployee) {
    const created = await createEmployee(newEmployee);
    setEmployees((prev) => [created, ...prev]);
    setLoadError("");
    await loadHrMonitoringAndAudit();
    return created;
  }

  async function handleSelectEmployee(employee) {
    setSelectedEmployee(employee);
    setTaskNotice(null);
    await loadTasksForEmployee(employee);
  }

  async function handleSelectDocuments(employee) {
    setDocumentsEmployee(employee);
    setDocumentsNotice(null);
    await loadDocumentsForEmployee(employee);
  }

  async function handleGenerateTasks(employee) {
    setSelectedEmployee(employee);
    setGeneratingEmployeeId(employee.employee_id);
    setTasksError("");
    setTaskNotice(null);

    try {
      const result = await generateEmployeeTasks(employee.employee_id);
      setTasks(result.tasks);
      setTaskNotice({ type: "success", text: result.message });
      await loadHrMonitoringAndAudit();
    } catch (error) {
      if (error.status === 409) {
        setTaskNotice({ type: "warning", text: error.message });
        await loadTasksForEmployee(employee);
      } else {
        setTasksError(
          error.status === 403
            ? "Not allowed"
            : error.message || "Failed to generate onboarding tasks."
        );
      }
    } finally {
      setGeneratingEmployeeId("");
    }
  }

  async function handleHrMarkCompleted(taskId) {
    setUpdatingTaskId(taskId);
    setTasksError("");

    try {
      const updated = await updateTaskStatus(taskId, "Completed");
      setTasks((prev) =>
        prev.map((task) => (task.task_id === updated.task_id ? updated : task))
      );
      setTaskNotice({
        type: "success",
        text: `Marked "${updated.task_title}" as Completed.`,
      });
      await loadHrMonitoringAndAudit();
    } catch (error) {
      setTasksError(
        error.status === 403
          ? "Not allowed"
          : error.message || "Failed to update task status."
      );
    } finally {
      setUpdatingTaskId(null);
    }
  }

  async function handleDeptMarkCompleted(taskId) {
    setUpdatingTaskId(taskId);
    setDeptTasksError("");
    setDeptNotice(null);

    try {
      const updated = await updateTaskStatus(taskId, "Completed");
      setDeptTasks((prev) =>
        prev.map((task) =>
          task.task_id === updated.task_id
            ? { ...task, status: updated.status }
            : task
        )
      );
      setDeptNotice({
        type: "success",
        text: `Marked "${updated.task_title}" as Completed.`,
      });
    } catch (error) {
      setDeptTasksError(
        error.status === 403
          ? "Not allowed"
          : error.message || "Failed to update task status."
      );
    } finally {
      setUpdatingTaskId(null);
    }
  }

  async function handleUploadDocument(documentType, file) {
    if (!documentsEmployee) return;
    setUploadingDocType(documentType);
    setDocumentsError("");
    setDocumentsNotice(null);

    try {
      const updatedDoc = await uploadEmployeeDocument(
        documentsEmployee.employee_id,
        documentType,
        file
      );
      setDocuments((prev) =>
        prev.map((d) =>
          d.document_type === updatedDoc.document_type ? updatedDoc : d
        )
      );
      setDocumentsNotice({
        type: "success",
        text: `Uploaded ${updatedDoc.document_type} (${updatedDoc.original_filename}).`,
      });
    } catch (error) {
      setDocumentsError(error.message || "Failed to upload document.");
    } finally {
      setUploadingDocType("");
    }
  }

  async function handleReviewDocument(documentId, status, comment) {
    setReviewingDocId(documentId);
    setDocumentsError("");
    setDocumentsNotice(null);

    try {
      const updatedDoc = await reviewEmployeeDocument(
        documentId,
        status,
        comment
      );
      setDocuments((prev) =>
        prev.map((d) => (d.id === updatedDoc.id ? updatedDoc : d))
      );
      setDocumentsNotice({
        type: "success",
        text: `${updatedDoc.document_type} marked as ${updatedDoc.status}.`,
      });
      await Promise.all([refreshEmployeesList(), loadHrMonitoringAndAudit()]);
    } catch (error) {
      setDocumentsError(
        error.status === 403
          ? "Not allowed"
          : error.message || "Failed to review document."
      );
    } finally {
      setReviewingDocId(null);
    }
  }

  async function handleViewDocumentFile(documentId) {
    setDocumentsError("");
    try {
      await openDocumentFile(documentId);
    } catch (error) {
      setDocumentsError(
        error.status === 403
          ? "Not allowed"
          : error.message || "Failed to open document."
      );
    }
  }

  async function handleRunMonitoringCheck() {
    setIsRunningCheck(true);
    setMonitoringError("");
    setCheckNotice("");

    try {
      const res = await runMonitoringCheck();
      setRisks(res.risks);
      const updatedAlerts = await fetchAlerts();
      setAlerts(updatedAlerts);
      setCheckNotice(
        res.new_alerts_created > 0
          ? `Monitoring check complete: ${res.new_alerts_created} new High-risk alert(s) created.`
          : "Monitoring check complete: no new High-risk alerts needed today."
      );
    } catch (error) {
      setMonitoringError(
        error.status === 403
          ? "Not allowed"
          : error.message || "Failed to run monitoring check."
      );
    } finally {
      setIsRunningCheck(false);
    }
  }

  if (authChecking) {
    return (
      <div className="app-shell">
        <main className="login-container">
          <div className="card login-card">
            <div className="empty-state">Checking session...</div>
          </div>
        </main>
      </div>
    );
  }

  if (!currentUser) {
    return <LoginPage onLogin={handleLogin} sessionMessage={sessionMessage} />;
  }

  const departmentCount = new Set(employees.map((emp) => emp.department)).size;
  const highRiskCount = risks.filter((r) => r.risk === "High").length;

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="topbar-content">
          <div>
            <span className="eyebrow">HR Onboarding Multi-Agent System</span>
            <h1>HR Onboarding Dashboard</h1>
          </div>
          <div className="topbar-user-actions">
            <div className="status-pill">
              <span className="status-dot" />
              <span>{currentUser.name}</span>
              <span className="role-chip">{currentUser.role}</span>
            </div>
            <button
              type="button"
              className="btn-logout"
              onClick={handleLogout}
            >
              Logout
            </button>
          </div>
        </div>
      </header>

      <main className="dashboard-container">
        {currentUser.role === "HR" && (
          <>
            <section className="stats-grid" aria-label="HR summary">
              <div className="stat-card">
                <span className="stat-label">Total Registered Employees</span>
                <strong className="stat-value">{employees.length}</strong>
              </div>
              <div className="stat-card">
                <span className="stat-label">Departments Represented</span>
                <strong className="stat-value">{departmentCount}</strong>
              </div>
              <div className="stat-card">
                <span className="stat-label">High-Risk Employees</span>
                <strong className="stat-value">{highRiskCount}</strong>
              </div>
            </section>

            <section className="workspace-grid">
              <EmployeeForm onCreateEmployee={handleCreateEmployee} />
              <EmployeeTable
                employees={employees}
                isLoading={isLoading}
                error={loadError}
                selectedEmployeeId={selectedEmployee?.employee_id || ""}
                generatingEmployeeId={generatingEmployeeId}
                canGenerateTasks={true}
                onSelectEmployee={handleSelectEmployee}
                onSelectDocuments={handleSelectDocuments}
                onGenerateTasks={handleGenerateTasks}
              />
            </section>

            <DocumentsPanel
              mode="hr"
              employee={documentsEmployee}
              documents={documents}
              isLoading={documentsLoading}
              error={documentsError}
              notice={documentsNotice}
              uploadingDocType={uploadingDocType}
              reviewingDocId={reviewingDocId}
              onUploadDocument={handleUploadDocument}
              onReviewDocument={handleReviewDocument}
              onViewFile={handleViewDocumentFile}
            />

            <OnboardingTasksSection
              selectedEmployee={selectedEmployee}
              tasks={tasks}
              allowEdit={true}
              editableDepartment="HR"
              isLoading={tasksLoading}
              error={tasksError}
              notice={taskNotice}
              updatingTaskId={updatingTaskId}
              onMarkCompleted={handleHrMarkCompleted}
            />

            <AtRiskPanel
              risks={risks}
              alerts={alerts}
              isLoading={monitoringLoading}
              isRunningCheck={isRunningCheck}
              error={monitoringError}
              checkNotice={checkNotice}
              onRunCheck={handleRunMonitoringCheck}
            />

            <AuditLogPanel
              logs={auditLogs}
              isLoading={auditLoading}
              error={auditError}
            />
          </>
        )}

        {currentUser.role === "IT" && (
          <DepartmentTasksPanel
            title="IT Department Onboarding Tasks"
            subtitle="Onboarding tasks assigned to IT across all employees."
            tasks={deptTasks}
            isLoading={deptTasksLoading}
            error={deptTasksError}
            notice={deptNotice}
            updatingTaskId={updatingTaskId}
            onMarkCompleted={handleDeptMarkCompleted}
          />
        )}

        {currentUser.role === "Finance" && (
          <DepartmentTasksPanel
            title="Finance Department Onboarding Tasks"
            subtitle="Onboarding tasks assigned to Finance across all employees."
            tasks={deptTasks}
            isLoading={deptTasksLoading}
            error={deptTasksError}
            notice={deptNotice}
            updatingTaskId={updatingTaskId}
            onMarkCompleted={handleDeptMarkCompleted}
          />
        )}

        {currentUser.role === "Manager" && (
          <DepartmentTasksPanel
            title="Engineering, Product & Design Tasks"
            subtitle="Onboarding tasks assigned to Engineering, Product, and Design across all employees."
            tasks={deptTasks}
            isLoading={deptTasksLoading}
            error={deptTasksError}
            notice={deptNotice}
            updatingTaskId={updatingTaskId}
            onMarkCompleted={handleDeptMarkCompleted}
          />
        )}

        {currentUser.role === "Employee" && (
          <>
            <DocumentsPanel
              mode="employee"
              employee={documentsEmployee}
              documents={documents}
              isLoading={documentsLoading}
              error={documentsError}
              notice={documentsNotice}
              uploadingDocType={uploadingDocType}
              reviewingDocId={reviewingDocId}
              onUploadDocument={handleUploadDocument}
              onReviewDocument={handleReviewDocument}
              onViewFile={handleViewDocumentFile}
            />

            <OnboardingTasksSection
              selectedEmployee={selectedEmployee}
              tasks={tasks}
              progress={progress}
              allowEdit={false}
              isLoading={tasksLoading}
              error={tasksError}
              notice={taskNotice}
              updatingTaskId={updatingTaskId}
              onMarkCompleted={handleHrMarkCompleted}
            />
          </>
        )}
      </main>
    </div>
  );
}
