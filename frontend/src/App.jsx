import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import { InterviewFlowProvider } from './context/InterviewContext';
import { AdminRoute, ProtectedRoute } from './components/ProtectedRoute';

import LandingPage from './pages/LandingPage';
import RegisterPage from './pages/RegisterPage';
import LoginPage from './pages/LoginPage';
import ForgotPasswordPage from './pages/ForgotPasswordPage';
import DashboardPage from './pages/DashboardPage';
import ResumeUploadPage from './pages/ResumeUploadPage';
import ResumeAnalysisPage from './pages/ResumeAnalysisPage';
import JobRolePage from './pages/JobRolePage';
import LanguagePage from './pages/LanguagePage';
import ConfigureInterviewPage from './pages/ConfigureInterviewPage';
import QuestionGenerationPage from './pages/QuestionGenerationPage';
import VoiceInterviewPage from './pages/VoiceInterviewPage';
import InterviewResultPage from './pages/InterviewResultPage';
import InterviewHistoryPage from './pages/InterviewHistoryPage';
import ProfilePage from './pages/ProfilePage';
import AdminDashboardPage from './pages/AdminDashboardPage';

export default function App() {
  return (
    <AuthProvider>
      <InterviewFlowProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/" element={<LandingPage />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/forgot-password" element={<ForgotPasswordPage />} />

            <Route element={<ProtectedRoute />}>
              <Route path="/dashboard" element={<DashboardPage />} />
              <Route path="/resume-upload" element={<ResumeUploadPage />} />
              <Route path="/resume-analysis" element={<ResumeAnalysisPage />} />
              <Route path="/resume-analysis/:id" element={<ResumeAnalysisPage />} />
              <Route path="/job-role" element={<JobRolePage />} />
              <Route path="/language" element={<LanguagePage />} />
              <Route path="/configure-interview" element={<ConfigureInterviewPage />} />
              <Route path="/generate-questions/:interviewId" element={<QuestionGenerationPage />} />
              <Route path="/interview/:interviewId" element={<VoiceInterviewPage />} />
              <Route path="/results/:interviewId" element={<InterviewResultPage />} />
              <Route path="/history" element={<InterviewHistoryPage />} />
              <Route path="/profile" element={<ProfilePage />} />
            </Route>

            <Route element={<AdminRoute />}>
              <Route path="/admin" element={<AdminDashboardPage />} />
            </Route>

            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </InterviewFlowProvider>
    </AuthProvider>
  );
}
