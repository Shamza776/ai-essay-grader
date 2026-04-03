import React, { useState, useEffect } from 'react';
import { analytics, rubrics } from '../../services/api';
import {
  LineChart,
  Line,
  BarChart,
  Bar,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  AreaChart,
  Area
} from 'recharts';
import {
  CalendarIcon,
  ChartBarIcon,
  ChartPieIcon,
  ArrowDownTrayIcon,
} from '@heroicons/react/24/outline';

const Analytics = () => {
  const [summary, setSummary] = useState(null);
  const [rubricStats, setRubricStats] = useState([]);
  const [trends, setTrends] = useState([]);
  const [rubricsList, setRubricsList] = useState([]);
  const [selectedRubric, setSelectedRubric] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [timeRange, setTimeRange] = useState(30); // days

  const COLORS = ['#3B82F6', '#10B981', '#F59E0B', '#EF4444', '#8B5CF6', '#EC4899', '#31d9f7'];

  useEffect(() => {
    fetchAnalytics();
  }, [timeRange]);

  const fetchAnalytics = async () => {
    try {
      setLoading(true);
      
      // Fetch summary
      const summaryRes = await analytics.getSummary(timeRange);
      setSummary(summaryRes.data);
      
      // Fetch trends
      const trendsRes = await analytics.getTrends();
      setTrends(trendsRes.data || []);
      
      // Fetch rubrics for dropdown
      const rubricsRes = await rubrics.getAll();
      setRubricsList(rubricsRes.data || []);
      
      // Fetch stats for each rubric
      const statsPromises = (rubricsRes.data || []).map(r => 
        analytics.getRubricStats(r.id).catch(() => null)
      );
      const statsResults = await Promise.all(statsPromises);
      setRubricStats(statsResults.filter(s => s !== null));
      
      setError(null);
    } catch (err) {
      setError('Failed to load analytics');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleRubricSelect = async (rubricId) => {
    if (!rubricId) {
      setSelectedRubric(null);
      return;
    }
    
    try {
      const response = await analytics.getRubricStats(rubricId);
      setSelectedRubric(response.data);
    } catch (err) {
      setError('Failed to load rubric details');
    }
  };

  const exportAnalytics = () => {
    const dataStr = JSON.stringify({ summary, rubricStats, trends }, null, 2);
    const dataUri = 'data:application/json;charset=utf-8,'+ encodeURIComponent(dataStr);
    const exportFileDefaultName = `analytics_${new Date().toISOString().slice(0,10)}.json`;
    const linkElement = document.createElement('a');
    linkElement.setAttribute('href', dataUri);
    linkElement.setAttribute('download', exportFileDefaultName);
    linkElement.click();
  };

  if (loading) {
    return (
      <div className="flex justify-center items-center h-64">
        <div className="text-gray-600">Loading analytics...</div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded">
        {error}
      </div>
    );
  }

  const StatCard = ({ title, value, subtitle, icon: Icon, color }) => (
    <div className="bg-white rounded-lg shadow p-6">
      <div className="flex items-center justify-between">
        <div>
          <p className="text-sm text-gray-600 mb-1">{title}</p>
          <p className="text-3xl font-bold" style={{ color }}>{value}</p>
          {subtitle && <p className="text-xs text-gray-500 mt-1">{subtitle}</p>}
        </div>
        <div className="p-3 rounded-full" style={{ backgroundColor: color + '20' }}>
          <Icon className="h-6 w-6" style={{ color }} />
        </div>
      </div>
    </div>
  );

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex justify-between items-center">
        <h1 className="text-3xl font-bold text-gray-900">Analytics Dashboard</h1>
        <div className="flex items-center space-x-4">
          <select
            value={timeRange}
            onChange={(e) => setTimeRange(Number(e.target.value))}
            className="border border-gray-300 rounded px-3 py-2 focus:outline-none focus:border-blue-500"
          >
            <option value={7}>Last 7 days</option>
            <option value={30}>Last 30 days</option>
            <option value={90}>Last 90 days</option>
            <option value={365}>Last year</option>
          </select>
          <button
            onClick={exportAnalytics}
            className="bg-green-600 text-white px-4 py-2 rounded hover:bg-green-700 flex items-center"
          >
            <ArrowDownTrayIcon className="h-5 w-5 mr-2" />
            Export Data
          </button>
        </div>
      </div>

      {summary && (
        <>
          {/* Key Metrics */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
            <StatCard
              title="Total Essays"
              value={summary.total_essays || 0}
              icon={ChartBarIcon}
              color="#3B82F6"
            />
            <StatCard
              title="Average Score"
              value={`${(summary.average_score || 0).toFixed(1)}%`}
              subtitle={`Highest: ${summary.highest_score?.toFixed(1)}% | Lowest: ${summary.lowest_score?.toFixed(1)}%`}
              icon={ChartPieIcon}
              color="#10B981"
            />
            <StatCard
              title="Processing Time"
              value={`${(summary.average_processing_time || 0).toFixed(1)} seconds`}
              subtitle="Average per essay"
              icon={CalendarIcon}
              color="#F59E0B"
            />
            <StatCard
              title="Score Distribution"
              value={summary.score_distribution ? Object.values(summary.score_distribution).reduce((a, b) => a + b, 0) : 0}
              subtitle="Essays graded"
              icon={ChartBarIcon}
              color="#8B5CF6"
            />
          </div>

          {/* Score Distribution Chart */}
          <div className="bg-white rounded-lg shadow p-6">
            <h2 className="text-xl font-semibold mb-4">Score Distribution</h2>
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={Object.entries(summary.score_distribution || {}).map(([range, count]) => ({ range, count }))}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="range" />
                <YAxis />
                <Tooltip />
                <Legend />
                <Bar dataKey="count" fill="#3B82F6" />
              </BarChart>
            </ResponsiveContainer>
          </div>

          {/* Daily Submissions Chart */}
          <div className="bg-white rounded-lg shadow p-6">
            <h2 className="text-xl font-semibold mb-4">Daily Submissions</h2>
            <ResponsiveContainer width="100%" height={300}>
              <AreaChart data={summary.daily_submissions || []}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="date" />
                <YAxis />
                <Tooltip />
                <Legend />
                <Area type="monotone" dataKey="count" stroke="#3B82F6" fill="#3B82F6" fillOpacity={0.3} />
              </AreaChart>
            </ResponsiveContainer>
          </div>

          {/* Weekly Trends
          {trends.length > 0 && (
            <div className="bg-white rounded-lg shadow p-6">
              <h2 className="text-xl font-semibold mb-4">Weekly Grading Trends</h2>
              <ResponsiveContainer width="100%" height={300}>
                <LineChart data={trends}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="week" />
                  <YAxis yAxisId="left" />
                  <YAxis yAxisId="right" orientation="right" />
                  <Tooltip />
                  <Legend />
                  <Line yAxisId="left" type="monotone" dataKey="essay_count" stroke="#10B981" name="Essays Graded" />
                  <Line yAxisId="right" type="monotone" dataKey="average_score" stroke="#3B82F6" name="Avg Score" />
                </LineChart>
              </ResponsiveContainer>
            </div>
          )} */}

          {/* Rubric Performance
          {rubricStats.length > 0 && (
            <div className="bg-white rounded-lg shadow p-6">
              <h2 className="text-xl font-semibold mb-4">Rubric Performance</h2>
              <ResponsiveContainer width="100%" height={300}>
                <BarChart data={rubricStats}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="rubric_title" />
                  <YAxis />
                  <Tooltip />
                  <Legend />
                  <Bar dataKey="average_score" fill="#8B5CF6" name="Avg Score" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )} */}

          {/* Criterion Performance (if rubric selected) */}
          {rubricsList.length > 0 && (
            <div className="bg-white rounded-lg shadow p-6">
              <div className="flex justify-between items-center mb-4">
                <h2 className="text-xl font-semibold">Criterion Analysis</h2>
                <select
                  onChange={(e) => handleRubricSelect(e.target.value)}
                  className="border border-gray-300 rounded px-3 py-2 focus:outline-none focus:border-blue-500"
                >
                  <option value="">Select a rubric</option>
                  {rubricsList.map(r => (
                    <option key={r.id} value={r.id}>{r.title}</option>
                  ))}
                </select>
              </div>

              {selectedRubric && selectedRubric.criterion_performance && (
                <div className="space-y-6">
                  <ResponsiveContainer width="100%" height={300}>
                    <BarChart data={selectedRubric.criterion_performance}>
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis dataKey="criterion" />
                      <YAxis />
                      <Tooltip />
                      <Legend />
                      <Bar dataKey="average_score" fill="#10B981" name="Avg Score" />
                      <Bar dataKey="max_score" fill="#94A3B8" name="Max Score" />
                    </BarChart>
                  </ResponsiveContainer>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    {selectedRubric.criterion_performance.map((criterion, index) => (
                      <div key={index} className="bg-gray-50 p-4 rounded">
                        <div className="flex justify-between items-start">
                          <div>
                            <p className="font-medium text-gray-900">{criterion.criterion}</p>
                            <p className="text-sm text-gray-600">
                              Score: {criterion.average_score} / {criterion.max_score}
                            </p>
                          </div>
                          <div className="text-right">
                            <p className="text-lg font-bold text-blue-600">
                              {criterion.percentage}%
                            </p>
                            <p className="text-xs text-gray-500">
                              {criterion.sample_size} essays
                            </p>
                          </div>
                        </div>
                        <div className="mt-2 h-2 bg-gray-200 rounded-full overflow-hidden">
                          <div 
                            className="h-full bg-blue-600 rounded-full"
                            style={{ width: `${criterion.percentage}%` }}
                          />
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}

          {/* Summary Cards */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {/* Scores by Rubric */}
            <div className="bg-white rounded-lg shadow p-6">
              <h3 className="text-lg font-semibold mb-4">Scores by Rubric</h3>
              <div className="space-y-3">
                {Object.values(summary.scores_by_rubric || {}).map((rubric, index) => (
                  <div key={index}>
                    <div className="flex justify-between text-sm">
                      <span className="text-gray-600">{rubric.rubric_title}</span>
                      <span className="font-medium">{rubric.average?.toFixed(1)}%</span>
                    </div>
                    <div className="mt-1 h-1.5 bg-gray-200 rounded-full overflow-hidden">
                      <div 
                        className="h-full bg-blue-600 rounded-full"
                        style={{ width: `${rubric.average || 0}%` }}
                      />
                    </div>
                    <p className="text-xs text-gray-500 mt-1">{rubric.count} essays</p>
                  </div>
                ))}
              </div>
            </div>

            {/* Distribution Pie */}
            <div className="bg-white rounded-lg shadow p-6">
              <h3 className="text-lg font-semibold mb-4">Grade Distribution</h3>
              <ResponsiveContainer width="100%" height={200}>
                <PieChart>
                  <Pie
                    data={Object.entries(summary.score_distribution || {}).map(([name, value]) => ({ name, value }))}
                    cx="50%"
                    cy="50%"
                    innerRadius={60}
                    outerRadius={80}
                    paddingAngle={5}
                    dataKey="value"
                  >
                    {Object.entries(summary.score_distribution || {}).map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
              <div className="grid grid-cols-2 gap-2 mt-4">
                {Object.entries(summary.score_distribution || {}).map(([range, count], index) => (
                  <div key={range} className="flex items-center text-xs">
                    <span className="w-3 h-3 rounded-full mr-2" style={{ backgroundColor: COLORS[index % COLORS.length] }} />
                    <span className="text-gray-600">{range}: {count}</span>
                  </div>
                ))}
              </div>
            </div>

            {/* Quick Stats */}
            <div className="bg-white rounded-lg shadow p-6">
              <h3 className="text-lg font-semibold mb-4">Quick Stats</h3>
              <div className="space-y-4">
                <div>
                  <p className="text-sm text-gray-600">Total Processing Time</p>
                  <p className="text-2xl font-bold text-gray-900">
                    {(summary.total_processing_time || 0).toFixed(1)} seconds
                  </p>
                </div>
                <div>
                  <p className="text-sm text-gray-600">Essays per Day (avg)</p>
                  <p className="text-2xl font-bold text-gray-900">
                    {((summary.total_essays || 0) / timeRange).toFixed(1)}
                  </p>
                </div>
                {/* <div>
                  <p className="text-sm text-gray-600">Success Rate</p>
                  <p className="text-2xl font-bold text-green-600">
                    {summary.total_essays ? 
                      `${((Object.values(summary.score_distribution || {}).slice(0, -1).reduce((a, b) => a + b, 0) / summary.total_essays) * 100).toFixed(1)}%` 
                      : '0%'}
                  </p>
                </div> */}
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
};

export default Analytics;