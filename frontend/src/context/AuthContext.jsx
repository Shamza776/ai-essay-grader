import React, { createContext, useState, useContext, useEffect } from 'react';
import { auth } from '../services/api';

const AuthContext = createContext();

export const useAuth = () => useContext(AuthContext);

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    const token = localStorage.getItem('token');
    if (token) {
      loadUser();
    } else {
      setLoading(false);
    }
  }, []);

  const loadUser = async () => {
    try {
      const response = await auth.getMe();
      setUser(response.data);
    } catch (error) {
      localStorage.removeItem('token');
    } finally {
      setLoading(false);
    }
  };

  const login = async (username, password) => {
  try {
    setError('');
    const response = await auth.login(username, password);
    console.log('Login response:', response.data); // Debug
    
    // Make sure this is correct
    localStorage.setItem('token', response.data.access_token);
    
    await loadUser();
    return true;
  } catch (error) {
    console.error('Login error:', error);
    setError(error.response?.data?.detail || 'Login failed');
    return false;
  }
};

  const register = async (userData) => {
  try {
    setError('');
    console.log('Attempting registration:', userData);
    const response = await auth.register(userData);
    console.log('Registration success:', response.data);
    return true;
  } catch (error) {
    console.error('Registration error:', error);
    setError(error.response?.data?.detail || 'Registration failed');
    return false;
  }
};

  const logout = () => {
    localStorage.removeItem('token');
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, loading, error, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
};