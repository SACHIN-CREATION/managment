import React from 'react';
import { useAuth } from '../context/AuthContext';
import ChairmanDashboard from './ChairmanDashboard';
import ResidentDashboard from './ResidentDashboard';

const Dashboard = () => {
  const { user } = useAuth();

  if (!user) {
    return null;
  }

  return user.role === 'chairman' ? <ChairmanDashboard /> : <ResidentDashboard />;
};

export default Dashboard;
