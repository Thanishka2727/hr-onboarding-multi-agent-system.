import { useCallback, useEffect, useState } from "react";
import { fetchCurrentUser, loginUser } from "./api/auth";
import {
  clearStoredToken,
  getStoredToken,
  setStoredToken,
  setUnauthorizedHandler,
} from "./api/client";
import { createEmployee, fetchEmployees } from "./api/employees";
import {
  fetchEmployeeTasks,
  generateEmployeeTasks,
  updateTaskStatus,
} from "./api/tasks";
import EmployeeForm from "./components/EmployeeForm";
import EmployeeTable from "./components/EmployeeTable";
import LoginPage from "./components/LoginPage";
import OnboardingTasksSection from "./components/OnboardingTasksSection";
import "./App.css";

export default function App() {
  const [currentUser, setCurrentUser] = useState(null);
  const [authChecking, setAuthChecking] = useState(Boolean(getStoredToken()));
  const [sessionMessage, setSessionMessage] = useState("");

  const [employees, setEmployees] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [loadError, setLoadError] = useState("");

  const [selectedEmployee, setSelectedEmployee] = useState(null);
  const [tasks, setTasks] = useState([]);
  const [tasksLoading, setTasksLoading] = useState(false);
  const [tasksError, setTasksError] = useState("");
  const [taskNotice, setTaskNotice] = useState(null);
  const [generatingEmployeeId, setGeneratingEmployeeId] = useState("");
  const [updatingTaskId, setUpdatingTaskId] = useState(null);

  const resetWorkspaceState = useCallback(() => {
    setEmployees([]);
    setLoadError("");
    setSelectedEmployee(null);
    setTasks([]);
    setTasksError("");
    setTaskNotice(null);
    setGeneratingEmployeeId("");
    setUpdatingTaskId(null);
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

  useEffect(() => {
    if (!currentUser) return;

    async function loadDashboardData() {
      if (currentUser.role === "Employee") {
        if (currentUser.employee_id) {
          const selfEmployee = {
            employee_id: currentUser.employee_id,
            employee_name: currentUser.name,
            department: "Assigned Profile",
            job_role: "Employee",
          };
          setSelectedEmployee(selfEmployee);
          await loadTasksForEmployee(selfEmployee);
        } else {
          setTasksError("No employee profile is linked to this account.");
        }
        return;
      }

      setIsLoading(true);
      setLoadError("");
      try {
        const data = await fetchEmployees();
        setEmployees(data);
      } catch (error) {
        setEmployees([]);
        setLoadError(
          error.status === 403
            ? "Not allowed"
            : error.message ||
                "Could not connect to the backend API. Make sure FastAPI is running."
        );
      } finally {
        setIsLoading(false);
      }
    }

    loadDashboardData();
  }, [currentUser, loadTasksForEmployee]);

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
    return created;
  }

  async function handleSelectEmployee(employee) {
    setSelectedEmployee(employee);
    setTaskNotice(null);
    await loadTasksForEmployee(employee);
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

  async function handleMarkCompleted(taskId) {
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

  const isHR = currentUser.role === "HR";
  const isEmployee = currentUser.role === "Employee";
  const departmentCount = new Set(employees.map((emp) => emp.department)).size;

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
        {!isEmployee && (
          <>
            <section className="stats-grid" aria-label="Onboarding summary">
              <div className="stat-card">
                <span className="stat-label">Total Registered Employees</span>
                <strong className="stat-value">{employees.length}</strong>
              </div>
              <div className="stat-card">
                <span className="stat-label">Departments Represented</span>
                <strong className="stat-value">{departmentCount}</strong>
              </div>
              <div className="stat-card">
                <span className="stat-label">Selected Employee Tasks</span>
                <strong className="stat-value">
                  {selectedEmployee ? tasks.length : "—"}
                </strong>
              </div>
            </section>

            <section
              className={isHR ? "workspace-grid" : "workspace-grid-single"}
            >
              {isHR && <EmployeeForm onCreateEmployee={handleCreateEmployee} />}
              <EmployeeTable
                employees={employees}
                isLoading={isLoading}
                error={loadError}
                selectedEmployeeId={selectedEmployee?.employee_id || ""}
                generatingEmployeeId={generatingEmployeeId}
                canGenerateTasks={isHR}
                onSelectEmployee={handleSelectEmployee}
                onGenerateTasks={handleGenerateTasks}
              />
            </section>
          </>
        )}

        <OnboardingTasksSection
          selectedEmployee={selectedEmployee}
          tasks={tasks}
          isLoading={tasksLoading}
          error={tasksError}
          notice={taskNotice}
          updatingTaskId={updatingTaskId}
          onMarkCompleted={handleMarkCompleted}
        />
      </main>
    </div>
  );
}
