import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { essays, rubrics, analytics } from '../../services/api';
import {
  DocumentTextIcon,
  ClipboardDocumentListIcon,
  ChartBarIcon,
  ClockIcon,
  ArrowUpIcon,
  ArrowDownIcon,
} from '@heroicons/react/24/outline';

const Dashboard = () => {
  const [stats, setStats] = useState({
    totalEssays: 0,
    gradedEssays: 0,
    pendingEssays: 0,
    totalRubrics: 0,
    averageScore: 0,
    recentEssays: [],
    rubricPerformance: [],
    loading: true,
    error: null
  });

  useEffect(() => {
    fetchDashboardData();
  }, []);

  const fetchDashboardData = async () => {
    try {
      // Fetch essays
      const essaysRes = await essays.getAll();
      const essaysList = essaysRes.data || [];
      
      // Fetch rubrics
      const rubricsRes = await rubrics.getAll();
      const rubricsList = rubricsRes.data || [];
      
      // Fetch analytics summary
      const analyticsRes = await analytics.getSummary(30);
      const analyticsData = analyticsRes.data || {};

      // Calculate stats
      const graded = essaysList.filter(e => e.status === 'graded').length;
      const pending = essaysList.filter(e => e.status === 'uploaded' || e.status === 'processing').length;
      
      // Get recent essays (last 5)
      const recent = [...essaysList]
        .sort((a, b) => new Date(b.uploaded_at) - new Date(a.uploaded_at))
        .slice(0, 5);

      setStats({
        totalEssays: essaysList.length,
        gradedEssays: graded,
        pendingEssays: pending,
        totalRubrics: rubricsList.length,
        averageScore: analyticsData.average_score || 0,
        recentEssays: recent,
        rubricPerformance: analyticsData.scores_by_rubric || {},
        loading: false,
        error: null
      });
    } catch (error) {
      console.error('Error fetching dashboard data:', error);
      setStats(prev => ({
        ...prev,
        loading: false,
        error: 'Failed to load dashboard data'
      }));
    }
  };

  const StatCard = ({ title, value, icon: Icon, color, subtitle }) => (
    <div className="bg-white rounded-lg shadow p-6">
      <div className="flex items-center justify-between">
        <div>
          <p className="text-sm text-gray-600 mb-1">{title}</p>
          <p className="text-3xl font-bold" style={{ color }}>{value}</p>
          {subtitle && <p className="text-xs text-gray-500 mt-1">{subtitle}</p>}
        </div>
        <div className="p-3 rounded-full" style={{ backgroundColor: color + '20' }}>
          <Icon className="h-8 w-8" style={{ color }} />
        </div>
      </div>
    </div>
  );

  const RecentEssayRow = ({ essay }) => (
    <tr className="hover:bg-gray-50">
      <td className="px-6 py-4 whitespace-nowrap">
        <div className="text-sm font-medium text-gray-900">{essay.filename}</div>
        <div className="text-xs text-gray-500">
          {new Date(essay.uploaded_at).toLocaleDateString()}
        </div>
      </td>
      <td className="px-6 py-4 whitespace-nowrap">
        <span className={`px-2 py-1 text-xs rounded-full ${
          essay.status === 'graded' ? 'bg-green-100 text-green-800' :
          essay.status === 'processing' ? 'bg-yellow-100 text-yellow-800' :
          'bg-gray-100 text-gray-800'
        }`}>
          {essay.status}
        </span>
      </td>
      <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
        {essay.total_score ? `${essay.total_score.toFixed(1)}%` : '-'}
      </td>
      <td className="px-6 py-4 whitespace-nowrap text-right text-sm font-medium">
        <Link 
          to={`/essays?id=${essay.id}`} 
          className="text-blue-600 hover:text-blue-900"
        >
          View
        </Link>
      </td>
    </tr>
  );

  if (stats.loading) {
    return (
      <div className="flex justify-center items-center h-64">
        <div className="text-gray-600">Loading dashboard...</div>
      </div>
    );
  }

  if (stats.error) {
    return (
      <div className="bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded">
        {stats.error}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <h1 className="text-3xl font-bold text-gray-900">Dashboard</h1>
        <Link
          to="/essays/upload"
          className="bg-blue-600 text-white px-4 py-2 rounded hover:bg-blue-700"
        >
          + Upload New Essay
        </Link>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <StatCard
          title="Total Essays"
          value={stats.totalEssays}
          icon={DocumentTextIcon}
          color="#3B82F6"
        />
        <StatCard
          title="Graded"
          value={stats.gradedEssays}
          icon={ChartBarIcon}
          color="#10B981"
          subtitle={stats.totalEssays ? `${Math.round((stats.gradedEssays / stats.totalEssays) * 100)}% completion` : ''}
        />
        <StatCard
          title="Pending"
          value={stats.pendingEssays}
          icon={ClockIcon}
          color="#F59E0B"
        />
        <StatCard
          title="Rubrics"
          value={stats.totalRubrics}
          icon={ClipboardDocumentListIcon}
          color="#8B5CF6"
        />
      </div>

      {/* Average Score Card */}
      <div className="bg-white rounded-lg shadow p-6">
        <h2 className="text-xl font-semibold mb-4">Overall Performance</h2>
        <div className="flex items-center space-x-4">
          <div className="flex-1">
            <div className="h-4 bg-gray-200 rounded-full overflow-hidden">
              <div 
                className="h-full bg-blue-600 rounded-full"
                style={{ width: `${stats.averageScore}%` }}
              />
            </div>
          </div>
          <div className="text-2xl font-bold text-blue-600">
            {stats.averageScore.toFixed(1)}%
          </div>
        </div>
        <p className="text-sm text-gray-600 mt-2">
          Average score across {stats.gradedEssays} graded essays
        </p>
      </div>

      {/* Recent Essays */}
      <div className="bg-white rounded-lg shadow">
        <div className="px-6 py-4 border-b border-gray-200">
          <h2 className="text-xl font-semibold">Recent Essays</h2>
        </div>
        <div className="overflow-x-auto">
          {stats.recentEssays.length > 0 ? (
            <table className="min-w-full divide-y divide-gray-200">
              <thead className="bg-gray-50">
                <tr>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Filename
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Status
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Score
                  </th>
                  <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Action
                  </th>
                </tr>
              </thead>
              <tbody className="bg-white divide-y divide-gray-200">
                {stats.recentEssays.map((essay) => (
                  <RecentEssayRow key={essay.id} essay={essay} />
                ))}
              </tbody>
            </table>
          ) : (
            <div className="text-center py-8 text-gray-500">
              No essays yet. Click "Upload New Essay" to get started.
            </div>
          )}
        </div>
      </div>

      {/* Rubric Performance */}
      {Object.keys(stats.rubricPerformance).length > 0 && (
        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-xl font-semibold mb-4">Rubric Performance</h2>
          <div className="space-y-4">
            {Object.values(stats.rubricPerformance).map((rubric, index) => (
              <div key={index}>
                <div className="flex justify-between text-sm mb-1">
                  <span className="font-medium">{rubric.rubric_title}</span>
                  <span className="text-gray-600">
                    {rubric.average?.toFixed(1)}% ({rubric.count} essays)
                  </span>
                </div>
                <div className="h-2 bg-gray-200 rounded-full overflow-hidden">
                  <div 
                    className="h-full bg-green-500 rounded-full"
                    style={{ width: `${rubric.average || 0}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Quick Actions */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <Link
          to="/rubrics/new"
          className="bg-white p-4 rounded-lg shadow hover:shadow-md transition-shadow"
        >
          <h3 className="font-semibold mb-2">Create Rubric</h3>
          <p className="text-sm text-gray-600">Define grading criteria for your essays</p>
        </Link>
        {/* <Link
          to="/essays/batch"
          className="bg-white p-4 rounded-lg shadow hover:shadow-md transition-shadow"
        >
          <h3 className="font-semibold mb-2">Batch Grade</h3>
          <p className="text-sm text-gray-600">Grade multiple essays at once</p>
        </Link> */}
        <Link
          to="/analytics"
          className="bg-white p-4 rounded-lg shadow hover:shadow-md transition-shadow"
        >
          <h3 className="font-semibold mb-2">View Analytics</h3>
          <p className="text-sm text-gray-600">See detailed performance insights</p>
        </Link>
      </div>
    </div>
  );
};

export default Dashboard;