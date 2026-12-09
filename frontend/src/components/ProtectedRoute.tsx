import React from 'react';
import { Navigate, useLocation } from 'react-router-dom';
import { Loader2 } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export const ProtectedRoute: React.FC<{ children: React.ReactNode; requireAdmin?: boolean }> = ({
  children,
  requireAdmin = false,
}) => {
  const { user, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div className="flex min-h-[60vh] items-center justify-center">
        <Loader2 className="h-8 w-8 animate-spin text-blue-600" />
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" state={{ from: location.pathname }} replace />;
  }

  if (requireAdmin && user.role !== 'admin') {
    return (
      <div className="mx-auto max-w-lg py-16 text-center">
        <div className="glass-card p-8">
          <h2 className="text-xl font-bold text-slate-900 dark:text-white">Administrator Access Required</h2>
          <p className="mt-2 text-sm text-slate-600 dark:text-slate-400">
            Your current role ({user.role}) does not have permission to view the Admin Security Portal.
          </p>
        </div>
      </div>
    );
  }

  return <>{children}</>;
};
