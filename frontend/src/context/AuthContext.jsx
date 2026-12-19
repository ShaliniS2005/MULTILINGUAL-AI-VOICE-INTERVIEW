import { createContext, useCallback, useContext, useEffect, useState } from 'react';
import api from '../api/client';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try {
      const saved = localStorage.getItem('voxhire_user');
      return saved ? JSON.parse(saved) : null;
    } catch {
      return null;
    }
  });
  const [token, setToken] = useState(() => localStorage.getItem('voxhire_token'));
  const [loading, setLoading] = useState(Boolean(localStorage.getItem('voxhire_token')));

  const saveSession = useCallback((nextToken, nextUser) => {
    localStorage.setItem('voxhire_token', nextToken);
    localStorage.setItem('voxhire_user', JSON.stringify(nextUser));
    setToken(nextToken);
    setUser(nextUser);
  }, []);

  const logout = useCallback(() => {
    localStorage.removeItem('voxhire_token');
    localStorage.removeItem('voxhire_user');
    sessionStorage.removeItem('voxhire_interview_flow');
    setToken(null);
    setUser(null);
  }, []);

  const refreshUser = useCallback(async () => {
    const activeToken = localStorage.getItem('voxhire_token');
    if (!activeToken) {
      setLoading(false);
      return null;
    }
    try {
      const { data } = await api.get('/api/auth/me');
      localStorage.setItem('voxhire_user', JSON.stringify(data.user));
      setUser(data.user);
      return data.user;
    } catch {
      logout();
      return null;
    } finally {
      setLoading(false);
    }
  }, [logout]);

  useEffect(() => {
    if (token) {
      refreshUser();
    } else {
      setLoading(false);
    }
  }, [token, refreshUser]);

  const register = async (formValues) => {
    const { data } = await api.post('/api/auth/register', formValues);
    saveSession(data.access_token, data.user);
    return data;
  };

  const login = async (credentials) => {
    const { data } = await api.post('/api/auth/login', credentials);
    saveSession(data.access_token, data.user);
    return data;
  };

  const updateUserLocal = (updatedUser) => {
    localStorage.setItem('voxhire_user', JSON.stringify(updatedUser));
    setUser(updatedUser);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        loading,
        isAuthenticated: Boolean(token && user),
        register,
        login,
        logout,
        refreshUser,
        updateUserLocal,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
