import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { ProtectedRoute } from './components/ProtectedRoute';
import { AuthProvider } from './context/AuthContext';
import { ThemeProvider } from './context/ThemeContext';
import { AppLayout } from './layouts/AppLayout';
import { AdminDashboardPage } from './pages/AdminDashboardPage';
import { AgentMonitorPage } from './pages/AgentMonitorPage';
import { ForgotPasswordPage, LoginPage, ProfilePage, SignupPage } from './pages/AuthPages';
import { BrowseItemsPage } from './pages/BrowseItemsPage';
import { CampusMapPage } from './pages/CampusMapPage';
import { DashboardPage } from './pages/DashboardPage';
import { ItemDetailPage } from './pages/ItemDetailPage';
import { LandingPage } from './pages/LandingPage';
import { MatchesPage } from './pages/MatchesPage';
import { NotificationsPage } from './pages/NotificationsPage';
import { RecoveryPage } from './pages/RecoveryPage';
import { ReportItemPage } from './pages/ReportItemPage';
import { VerificationPage } from './pages/VerificationPage';

const App: React.FC = () => {
  return (
    <ThemeProvider>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/" element={<LandingPage />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/signup" element={<SignupPage />} />
            <Route path="/forgot-password" element={<ForgotPasswordPage />} />
            <Route path="/reset-password" element={<ForgotPasswordPage />} />

            <Route
              path="/dashboard"
              element={
                <AppLayout>
                  <ProtectedRoute>
                    <DashboardPage />
                  </ProtectedRoute>
                </AppLayout>
              }
            />
            <Route
              path="/profile"
              element={
                <AppLayout>
                  <ProtectedRoute>
                    <ProfilePage />
                  </ProtectedRoute>
                </AppLayout>
              }
            />
            <Route
              path="/report-lost"
              element={
                <AppLayout>
                  <ProtectedRoute>
                    <ReportItemPage mode="lost" />
                  </ProtectedRoute>
                </AppLayout>
              }
            />
            <Route
              path="/report-found"
              element={
                <AppLayout>
                  <ProtectedRoute>
                    <ReportItemPage mode="found" />
                  </ProtectedRoute>
                </AppLayout>
              }
            />
            <Route
              path="/browse"
              element={
                <AppLayout>
                  <BrowseItemsPage />
                </AppLayout>
              }
            />
            <Route
              path="/items/:type/:id"
              element={
                <AppLayout>
                  <ItemDetailPage />
                </AppLayout>
              }
            />
            <Route
              path="/matches"
              element={
                <AppLayout>
                  <ProtectedRoute>
                    <MatchesPage />
                  </ProtectedRoute>
                </AppLayout>
              }
            />
            <Route
              path="/matches/:matchId"
              element={
                <AppLayout>
                  <ProtectedRoute>
                    <MatchesPage />
                  </ProtectedRoute>
                </AppLayout>
              }
            />
            <Route
              path="/verification"
              element={
                <AppLayout>
                  <ProtectedRoute>
                    <VerificationPage />
                  </ProtectedRoute>
                </AppLayout>
              }
            />
            <Route
              path="/verification/:matchId"
              element={
                <AppLayout>
                  <ProtectedRoute>
                    <VerificationPage />
                  </ProtectedRoute>
                </AppLayout>
              }
            />
            <Route
              path="/notifications"
              element={
                <AppLayout>
                  <ProtectedRoute>
                    <NotificationsPage />
                  </ProtectedRoute>
                </AppLayout>
              }
            />
            <Route
              path="/recovery"
              element={
                <AppLayout>
                  <ProtectedRoute>
                    <RecoveryPage />
                  </ProtectedRoute>
                </AppLayout>
              }
            />
            <Route
              path="/recovery/:recoveryId"
              element={
                <AppLayout>
                  <ProtectedRoute>
                    <RecoveryPage />
                  </ProtectedRoute>
                </AppLayout>
              }
            />
            <Route
              path="/agents"
              element={
                <AppLayout>
                  <AgentMonitorPage />
                </AppLayout>
              }
            />
            <Route
              path="/campus-map"
              element={
                <AppLayout>
                  <CampusMapPage />
                </AppLayout>
              }
            />
            <Route
              path="/admin"
              element={
                <AppLayout>
                  <ProtectedRoute requireAdmin>
                    <AdminDashboardPage />
                  </ProtectedRoute>
                </AppLayout>
              }
            />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </ThemeProvider>
  );
};

export default App;
