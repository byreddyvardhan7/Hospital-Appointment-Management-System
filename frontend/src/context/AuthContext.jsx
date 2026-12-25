import { createContext, useCallback, useContext, useEffect, useState } from 'react';
import api from '../api/client';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try {
      const raw = localStorage.getItem('carepulse_user');
      return raw ? JSON.parse(raw) : null;
    } catch {
      return null;
    }
  });
  const [token, setToken] = useState(() => localStorage.getItem('carepulse_token'));
  const [loading, setLoading] = useState(Boolean(localStorage.getItem('carepulse_token')));

  const clearSession = useCallback(() => {
    localStorage.removeItem('carepulse_token');
    localStorage.removeItem('carepulse_user');
    setToken(null);
    setUser(null);
  }, []);

  const refreshUser = useCallback(async () => {
    if (!localStorage.getItem('carepulse_token')) {
      setLoading(false);
      return null;
    }
    try {
      const { data } = await api.get('/api/auth/me');
      setUser(data);
      localStorage.setItem('carepulse_user', JSON.stringify(data));
      return data;
    } catch {
      clearSession();
      return null;
    } finally {
      setLoading(false);
    }
  }, [clearSession]);

  useEffect(() => {
    refreshUser();
    const onUnauthorized = () => clearSession();
    window.addEventListener('carepulse:unauthorized', onUnauthorized);
    return () => window.removeEventListener('carepulse:unauthorized', onUnauthorized);
  }, [refreshUser, clearSession]);

  const login = async (email, password) => {
    const { data } = await api.post('/api/auth/login', { email, password });
    localStorage.setItem('carepulse_token', data.access_token);
    localStorage.setItem('carepulse_user', JSON.stringify(data.user));
    setToken(data.access_token);
    setUser(data.user);
    return data.user;
  };

  const register = async (payload) => {
    const { data } = await api.post('/api/auth/register', payload);
    localStorage.setItem('carepulse_token', data.access_token);
    localStorage.setItem('carepulse_user', JSON.stringify(data.user));
    setToken(data.access_token);
    setUser(data.user);
    return data.user;
  };

  const logout = () => clearSession();

  const updateLocalUser = (nextUser) => {
    setUser(nextUser);
    localStorage.setItem('carepulse_user', JSON.stringify(nextUser));
  };

  const dashboardPath = (role) => {
    if (role === 'admin') return '/admin';
    if (role === 'doctor') return '/doctor';
    return '/patient';
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        loading,
        isAuthenticated: Boolean(user && token),
        login,
        register,
        logout,
        refreshUser,
        updateLocalUser,
        dashboardPath,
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
