import { Navigate, Route, Routes } from "react-router-dom";
import { getToken } from "./api";
import Login from "./pages/Login.jsx";
import Jobs from "./pages/Jobs.jsx";
import JobDetail from "./pages/JobDetail.jsx";
import InterviewDetail from "./pages/InterviewDetail.jsx";
import CandidateInterview from "./pages/CandidateInterview.jsx";

function Private({ children }) {
  if (!getToken()) return <Navigate to="/login" replace />;
  return children;
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/interview/:token" element={<CandidateInterview />} />
      <Route
        path="/"
        element={
          <Private>
            <Jobs />
          </Private>
        }
      />
      <Route
        path="/jobs/:id"
        element={
          <Private>
            <JobDetail />
          </Private>
        }
      />
      <Route
        path="/interviews/:id"
        element={
          <Private>
            <InterviewDetail />
          </Private>
        }
      />
    </Routes>
  );
}
