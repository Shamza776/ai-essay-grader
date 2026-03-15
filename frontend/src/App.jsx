import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import Login from './components/auth/Login';
import Register from './components/auth/Register';
import Dashboard from './components/dashboard/Dashboard';
import Essays from './components/essays/Essays';
import Rubrics from './components/rubrics/Rubrics';
import Analytics from './components/analytics/Analytics';
import Navbar from './components/layout/Navbar';
import EssayDetail from './components/essays/EssayDetail';
import BatchProcess from './components/essays/BatchProcess';
import Profile from './components/auth/Profile';

const PrivateRoute = ({ children }) => {
  const { user, loading } = useAuth();
  
  if (loading) {
    return <div className="flex justify-center items-center h-screen">Loading...</div>;
  }
  
  return user ? children : <Navigate to="/login" />;
};

function AppContent() {
  const { user } = useAuth();
  
  return (
    <div className="min-h-screen bg-gray-100">
      {user && <Navbar />}
      <div className="container mx-auto px-4 py-8">
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
          <Route path="/" element={<Navigate to="/dashboard" />} />
          <Route 
            path="/profile" 
            element={
             <PrivateRoute>
                <Profile />
            </PrivateRoute>
            } 
          />

          <Route 
            path="/dashboard" 
            element={
              <PrivateRoute>
                <Dashboard />
              </PrivateRoute>
            } 
          />
          <Route 
            path="/essays" 
            element={
              <PrivateRoute>
                <Essays />
              </PrivateRoute>
            } 
          />
          <Route 
          path="/essays/:id" 
          element={
           <PrivateRoute>
              <EssayDetail />
          </PrivateRoute>
            } 
          />
          <Route 
          path="/essays/batch" 
          element={
          <PrivateRoute>
            <BatchProcess />
          </PrivateRoute>
  } 
/>
          <Route 
            path="/rubrics" 
            element={
              <PrivateRoute>
                <Rubrics />
              </PrivateRoute>
            } 
          />
          <Route 
            path="/analytics" 
            element={
              <PrivateRoute>
                <Analytics />
              </PrivateRoute>
            } 
          />
        </Routes>
      </div>
    </div>
  );
}

function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <AppContent />
      </AuthProvider>
    </BrowserRouter>
  );
}

export default App;