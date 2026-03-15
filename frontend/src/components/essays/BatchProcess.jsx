import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { essays, rubrics, batch } from '../../services/api';
import {
  ArrowLeftIcon,
  DocumentTextIcon,
  CheckCircleIcon,
  XCircleIcon,
  ClockIcon,
  ArrowPathIcon,
  ArrowDownTrayIcon,
} from '@heroicons/react/24/outline';

const BatchProcess = () => {
  const navigate = useNavigate();
  const [essaysList, setEssaysList] = useState([]);
  const [rubricsList, setRubricsList] = useState([]);
  const [selectedEssays, setSelectedEssays] = useState([]);
  const [selectedRubric, setSelectedRubric] = useState('');
  const [batchJobs, setBatchJobs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [processing, setProcessing] = useState(false);
  const [error, setError] = useState(null);
  const [activeJob, setActiveJob] = useState(null);

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchJobs, 5000); // Poll for job updates every 5 seconds
    return () => clearInterval(interval);
  }, []);

  const fetchData = async () => {
    try {
      setLoading(true);
      const [essaysRes, rubricsRes, jobsRes] = await Promise.all([
        essays.getAll(),
        rubrics.getAll(),
        batch.getJobs()
      ]);
      
      // Only show ungraded or failed essays
      const unprocessedEssays = (essaysRes.data || []).filter(
        e => e.status === 'uploaded' || e.status === 'failed'
      );
      
      setEssaysList(unprocessedEssays);
      setRubricsList(rubricsRes.data || []);
      setBatchJobs(jobsRes.data || []);
      
      // Check for active jobs
      const active = (jobsRes.data || []).find(j => j.status === 'processing' || j.status === 'pending');
      if (active) {
        setActiveJob(active);
      }
      
      setError(null);
    } catch (err) {
      setError('Failed to load data');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const fetchJobs = async () => {
    try {
      const jobsRes = await batch.getJobs();
      setBatchJobs(jobsRes.data || []);
      
      // Update active job
      const active = (jobsRes.data || []).find(j => j.status === 'processing' || j.status === 'pending');
      if (active) {
        setActiveJob(active);
      } else {
        setActiveJob(null);
      }
    } catch (err) {
      console.error('Failed to fetch jobs:', err);
    }
  };

  const handleSelectAll = () => {
    if (selectedEssays.length === essaysList.length) {
      setSelectedEssays([]);
    } else {
      setSelectedEssays(essaysList.map(e => e.id));
    }
  };

  const handleSelectEssay = (essayId) => {
    if (selectedEssays.includes(essayId)) {
      setSelectedEssays(selectedEssays.filter(id => id !== essayId));
    } else {
      setSelectedEssays([...selectedEssays, essayId]);
    }
  };

  const handleStartBatch = async () => {
    if (selectedEssays.length === 0) {
      setError('Please select at least one essay');
      return;
    }
    
    if (!selectedRubric) {
      setError('Please select a rubric');
      return;
    }
    
    try {
      setProcessing(true);
      setError(null);
      
      const response = await batch.create(selectedEssays, selectedRubric);
      setActiveJob(response.data);
      
      // Clear selection
      setSelectedEssays([]);
      setSelectedRubric('');
      
      // Refresh jobs
      await fetchJobs();
      
    } catch (err) {
      setError('Failed to start batch processing');
      console.error(err);
    } finally {
      setProcessing(false);
    }
  };

  const handleCancelBatch = () => {
    setSelectedEssays([]);
    setSelectedRubric('');
    setError(null);
  };

  const getStatusIcon = (status) => {
    switch (status) {
      case 'completed':
        return <CheckCircleIcon className="h-5 w-5 text-green-500" />;
      case 'processing':
        return <ArrowPathIcon className="h-5 w-5 text-blue-500 animate-spin" />;
      case 'pending':
        return <ClockIcon className="h-5 w-5 text-yellow-500" />;
      case 'failed':
        return <XCircleIcon className="h-5 w-5 text-red-500" />;
      default:
        return <DocumentTextIcon className="h-5 w-5 text-gray-400" />;
    }
  };

  const formatDate = (dateString) => {
    if (!dateString) return 'N/A';
    return new Date(dateString).toLocaleString();
  };

  const getJobProgress = (job) => {
    if (!job || !job.essay_ids) return 0;
    const total = job.essay_ids.length;
    const completed = job.results?.length || 0;
    return Math.round((completed / total) * 100);
  };

  if (loading) {
    return (
      <div className="flex justify-center items-center h-64">
        <div className="text-gray-600">Loading batch processing...</div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center space-x-4">
        <button
          onClick={() => navigate('/essays')}
          className="p-2 hover:bg-gray-100 rounded"
        >
          <ArrowLeftIcon className="h-5 w-5 text-gray-600" />
        </button>
        <h1 className="text-3xl font-bold text-gray-900">Batch Processing</h1>
      </div>

      {error && (
        <div className="bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded">
          {error}
        </div>
      )}

      {/* Active Job Banner */}
      {activeJob && (
        <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-4">
              {getStatusIcon(activeJob.status)}
              <div>
                <h3 className="font-medium text-blue-800">
                  Batch Job #{activeJob.id} - {activeJob.status}
                </h3>
                <p className="text-sm text-blue-600">
                  Processing {activeJob.essay_ids?.length || 0} essays
                </p>
              </div>
            </div>
            <div className="flex items-center space-x-4">
              <div className="text-right">
                <p className="text-sm text-blue-600">
                  Progress: {getJobProgress(activeJob)}%
                </p>
                <p className="text-xs text-blue-500">
                  Started: {formatDate(activeJob.started_at)}
                </p>
              </div>
              <div className="w-32 h-2 bg-blue-200 rounded-full overflow-hidden">
                <div 
                  className="h-full bg-blue-600 rounded-full transition-all duration-500"
                  style={{ width: `${getJobProgress(activeJob)}%` }}
                />
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Selection Panel */}
      <div className="bg-white rounded-lg shadow p-6">
        <h2 className="text-xl font-semibold mb-4">Select Essays to Process</h2>
        
        {essaysList.length === 0 ? (
          <div className="text-center py-8 text-gray-500">
            No unprocessed essays found. Upload some essays first.
          </div>
        ) : (
          <>
            {/* Controls */}
            <div className="flex justify-between items-center mb-4">
              <div className="flex items-center space-x-4">
                <label className="flex items-center space-x-2">
                  <input
                    type="checkbox"
                    checked={selectedEssays.length === essaysList.length}
                    onChange={handleSelectAll}
                    className="rounded border-gray-300"
                  />
                  <span className="text-sm text-gray-700">Select All</span>
                </label>
                <span className="text-sm text-gray-500">
                  {selectedEssays.length} of {essaysList.length} selected
                </span>
              </div>
              
              <div className="flex items-center space-x-4">
                <select
                  value={selectedRubric}
                  onChange={(e) => setSelectedRubric(e.target.value)}
                  className="border border-gray-300 rounded px-3 py-2 focus:outline-none focus:border-blue-500"
                  disabled={processing}
                >
                  <option value="">Select Rubric</option>
                  {rubricsList.map(rubric => (
                    <option key={rubric.id} value={rubric.id}>
                      {rubric.title}
                    </option>
                  ))}
                </select>
                
                <button
                  onClick={handleStartBatch}
                  disabled={processing || selectedEssays.length === 0 || !selectedRubric}
                  className="bg-blue-600 text-white px-4 py-2 rounded hover:bg-blue-700 disabled:opacity-50 flex items-center"
                >
                  {processing ? (
                    <>
                      <ArrowPathIcon className="h-5 w-5 mr-2 animate-spin" />
                      Starting...
                    </>
                  ) : (
                    'Start Batch Processing'
                  )}
                </button>
                
                {selectedEssays.length > 0 && (
                  <button
                    onClick={handleCancelBatch}
                    className="text-gray-600 hover:text-gray-800"
                  >
                    Clear
                  </button>
                )}
              </div>
            </div>

            {/* Essays Table */}
            <div className="border rounded-lg overflow-hidden">
              <table className="min-w-full divide-y divide-gray-200">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="px-6 py-3 text-left">
                      <input
                        type="checkbox"
                        checked={selectedEssays.length === essaysList.length}
                        onChange={handleSelectAll}
                        className="rounded border-gray-300"
                      />
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Filename
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Uploaded
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Status
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Size
                    </th>
                  </tr>
                </thead>
                <tbody className="bg-white divide-y divide-gray-200">
                  {essaysList.map((essay) => (
                    <tr key={essay.id} className="hover:bg-gray-50">
                      <td className="px-6 py-4">
                        <input
                          type="checkbox"
                          checked={selectedEssays.includes(essay.id)}
                          onChange={() => handleSelectEssay(essay.id)}
                          className="rounded border-gray-300"
                        />
                      </td>
                      <td className="px-6 py-4">
                        <div className="flex items-center">
                          <DocumentTextIcon className="h-5 w-5 text-gray-400 mr-2" />
                          <span className="text-sm text-gray-900">{essay.filename}</span>
                        </div>
                      </td>
                      <td className="px-6 py-4 text-sm text-gray-500">
                        {new Date(essay.uploaded_at).toLocaleDateString()}
                      </td>
                      <td className="px-6 py-4">
                        <span className={`px-2 py-1 text-xs rounded-full ${
                          essay.status === 'uploaded' ? 'bg-yellow-100 text-yellow-800' : 'bg-red-100 text-red-800'
                        }`}>
                          {essay.status}
                        </span>
                      </td>
                      <td className="px-6 py-4 text-sm text-gray-500">
                        {essay.file_size ? `${(essay.file_size / 1024).toFixed(1)} KB` : 'N/A'}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
      </div>

      {/* Batch Job History */}
      {batchJobs.length > 0 && (
        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-xl font-semibold mb-4">Recent Batch Jobs</h2>
          <div className="space-y-4">
            {batchJobs.slice(0, 5).map((job) => (
              <div key={job.id} className="border rounded-lg p-4 hover:bg-gray-50">
                <div className="flex items-center justify-between">
                  <div className="flex items-center space-x-4">
                    {getStatusIcon(job.status)}
                    <div>
                      <p className="font-medium">Batch Job #{job.id}</p>
                      <p className="text-sm text-gray-600">
                        {job.essay_ids?.length || 0} essays • Rubric ID: {job.rubric_id}
                      </p>
                    </div>
                  </div>
                  
                  <div className="flex items-center space-x-6">
                    <div className="text-right">
                      <p className="text-sm text-gray-600">
                        Progress: {getJobProgress(job)}%
                      </p>
                      <p className="text-xs text-gray-500">
                        {job.status === 'completed' ? 'Completed: ' : 'Started: '}
                        {formatDate(job.completed_at || job.started_at || job.created_at)}
                      </p>
                    </div>
                    
                    <div className="w-32 h-2 bg-gray-200 rounded-full overflow-hidden">
                      <div 
                        className={`h-full rounded-full ${
                          job.status === 'completed' ? 'bg-green-500' :
                          job.status === 'failed' ? 'bg-red-500' :
                          'bg-blue-500'
                        }`}
                        style={{ width: `${getJobProgress(job)}%` }}
                      />
                    </div>
                    
                    {job.status === 'completed' && (
                      <button
                        onClick={() => navigate(`/essays?batch=${job.id}`)}
                        className="text-blue-600 hover:text-blue-800 text-sm"
                      >
                        View Results
                      </button>
                    )}
                    
                    {job.error_log && (
                      <div className="relative group">
                        <XCircleIcon className="h-5 w-5 text-red-500 cursor-help" />
                        <div className="absolute right-0 mt-2 w-64 p-2 bg-gray-800 text-white text-xs rounded opacity-0 group-hover:opacity-100 transition-opacity z-10">
                          {Array.isArray(job.error_log) 
                            ? job.error_log.map((err, i) => <div key={i}>{err.error || err}</div>)
                            : job.error_log
                          }
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Instructions */}
      <div className="bg-blue-50 border border-blue-200 rounded-lg p-6">
        <h3 className="font-medium text-blue-800 mb-2">About Batch Processing</h3>
        <ul className="list-disc list-inside text-sm text-blue-700 space-y-1">
          <li>Select multiple essays that need grading</li>
          <li>Choose a rubric to grade them against</li>
          <li>Essays will be processed in the background</li>
          <li>You can navigate away while processing continues</li>
          <li>Check back to see results and download exports</li>
        </ul>
      </div>
    </div>
  );
};

export default BatchProcess;