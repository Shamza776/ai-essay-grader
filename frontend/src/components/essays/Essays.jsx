import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { essays, rubrics } from '../../services/api';
import {
  ArrowUpTrayIcon,
  DocumentTextIcon,
  CheckCircleIcon,
  ClockIcon,
  XCircleIcon,
  FunnelIcon,
  ArrowDownTrayIcon,
  ArrowPathIcon,
} from '@heroicons/react/24/outline';

const Essays = () => {
  const [essaysList, setEssaysList] = useState([]);
  const [rubricsList, setRubricsList] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState('');
  const [filter, setFilter] = useState('all');
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedEssays, setSelectedEssays] = useState([]);
  const [showUploadModal, setShowUploadModal] = useState(false);
  const [uploadData, setUploadData] = useState({
    file: null,
    rubric_id: '',
  });
  const [uploadProgress, setUploadProgress] = useState(null);
  const [selectedFileName, setSelectedFileName] = useState('');
  const [processingId, setProcessingId] = useState(null); // Track which essay is being processed

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      setLoading(true);
      const [essaysRes, rubricsRes] = await Promise.all([
        essays.getAll(),
        rubrics.getAll()
      ]);
      setEssaysList(essaysRes.data || []);
      setRubricsList(rubricsRes.data || []);
      setError(null);
    } catch (err) {
      setError('Failed to load essays');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleFileChange = (e) => {
    const file = e.target.files[0];
    if (file) {
      setUploadData(prev => ({ ...prev, file }));
      setSelectedFileName(file.name);
    }
  };

  const handleUpload = async (e) => {
    e.preventDefault();
    
    if (!uploadData.file || !uploadData.rubric_id) {
      setError('Please select a file and rubric');
      return;
    }

    try {
      setUploadProgress(0);
      const response = await essays.upload(uploadData.file, uploadData.rubric_id);
      setUploadProgress(100);
      setShowUploadModal(false);
      setUploadData({ file: null, rubric_id: '' });
      setSelectedFileName('');
      
      await fetchData();
      setSuccess('Essay uploaded successfully!');
      setTimeout(() => setSuccess(''), 3000);
      
    } catch (err) {
      setError('Upload failed: ' + (err.response?.data?.detail || err.message));
    } finally {
      setUploadProgress(null);
    }
  };

  const handleProcess = async (essayId) => {
    setProcessingId(essayId); // Show loading indicator
    setError(null);
    setSuccess('');
    
    try {
      await essays.process(essayId);
      setSuccess(`Essay processed successfully!`);
      setTimeout(() => setSuccess(''), 3000);
      await fetchData();
    } catch (err) {
      setError('Failed to process essay: ' + (err.response?.data?.detail || err.message));
      console.error(err);
    } finally {
      setProcessingId(null);
    }
  };

  const handleDelete = async (essayId) => {
    if (!window.confirm('Are you sure you want to delete this essay?')) return;
    
    try {
      await essays.delete(essayId);
      setSuccess('Essay deleted successfully!');
      setTimeout(() => setSuccess(''), 3000);
      fetchData();
    } catch (err) {
      setError('Failed to delete essay');
    }
  };

  const handleExport = async (format = 'csv') => {
    try {
      const response = await essays.export(format);
      
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `essays_export.${format}`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      
      setSuccess(`Export successful! File downloaded as essays_export.${format}`);
      setTimeout(() => setSuccess(''), 3000);
    } catch (err) {
      setError('Export failed');
    }
  };

  const handleBatchExport = async () => {
    if (selectedEssays.length === 0) {
      setError('Please select at least one essay');
      return;
    }
    
    try {
      const response = await essays.batchExport(selectedEssays, 'excel');
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', 'selected_essays.xlsx');
      document.body.appendChild(link);
      link.click();
      link.remove();
      
      setSuccess(`Exported ${selectedEssays.length} essays successfully!`);
      setTimeout(() => setSuccess(''), 3000);
    } catch (err) {
      setError('Batch export failed');
    }
  };

  const handleSelectAll = () => {
    if (selectedEssays.length === filteredEssays.length) {
      setSelectedEssays([]);
    } else {
      setSelectedEssays(filteredEssays.map(e => e.id));
    }
  };

  const handleSelectEssay = (essayId) => {
    if (selectedEssays.includes(essayId)) {
      setSelectedEssays(selectedEssays.filter(id => id !== essayId));
    } else {
      setSelectedEssays([...selectedEssays, essayId]);
    }
  };

  const filteredEssays = essaysList.filter(essay => {
    const matchesFilter = filter === 'all' || essay.status === filter;
    const matchesSearch = essay.filename.toLowerCase().includes(searchTerm.toLowerCase());
    return matchesFilter && matchesSearch;
  });

  const getStatusIcon = (status) => {
    switch (status) {
      case 'graded':
        return <CheckCircleIcon className="h-5 w-5 text-green-500" />;
      case 'processing':
        return <ClockIcon className="h-5 w-5 text-yellow-500 animate-pulse" />;
      case 'failed':
        return <XCircleIcon className="h-5 w-5 text-red-500" />;
      default:
        return <DocumentTextIcon className="h-5 w-5 text-gray-400" />;
    }
  };

  const getRubricName = (rubricId) => {
    const rubric = rubricsList.find(r => r.id === rubricId);
    return rubric ? rubric.title : 'Unknown';
  };

  const UploadModal = () => (
    <div className="fixed inset-0 bg-gray-600 bg-opacity-50 overflow-y-auto h-full w-full z-50">
      <div className="relative top-20 mx-auto p-5 border w-96 shadow-lg rounded-md bg-white">
        <h3 className="text-lg leading-6 font-medium text-gray-900 mb-4">Upload Essay</h3>
        
        <form onSubmit={handleUpload}>
          <div className="mb-4">
            <label className="block text-gray-700 text-sm font-bold mb-2">
              Select Rubric
            </label>
            <select
              value={uploadData.rubric_id}
              onChange={(e) => setUploadData(prev => ({ ...prev, rubric_id: e.target.value }))}
              className="w-full px-3 py-2 border border-gray-300 rounded focus:outline-none focus:border-blue-500"
              required
            >
              <option value="">Choose a rubric...</option>
              {rubricsList.map(rubric => (
                <option key={rubric.id} value={rubric.id}>
                  {rubric.title}
                </option>
              ))}
            </select>
          </div>

          <div className="mb-4">
            <label className="block text-gray-700 text-sm font-bold mb-2">
              Choose File
            </label>
            <div className="flex items-center space-x-2">
              <label className="flex-1 cursor-pointer bg-gray-50 border border-gray-300 rounded px-4 py-2 hover:bg-gray-100 text-center">
                <span className="text-gray-600">
                  {selectedFileName || 'Click to select file'}
                </span>
                <input
                  type="file"
                  onChange={handleFileChange}
                  accept=".pdf,.txt,.jpg,.jpeg,.png"
                  className="hidden"
                />
              </label>
              {selectedFileName && (
                <button
                  type="button"
                  onClick={() => {
                    setUploadData(prev => ({ ...prev, file: null }));
                    setSelectedFileName('');
                  }}
                  className="text-red-500 hover:text-red-700"
                >
                  Clear
                </button>
              )}
            </div>
            <p className="text-xs text-gray-500 mt-1">
              Supported: PDF, TXT, JPG, PNG
            </p>
          </div>

          {uploadProgress !== null && (
            <div className="mb-4">
              <div className="flex justify-between text-xs text-gray-500 mb-1">
                <span>Uploading...</span>
                <span>{uploadProgress}%</span>
              </div>
              <div className="h-2 bg-gray-200 rounded-full overflow-hidden">
                <div 
                  className="h-full bg-blue-600 rounded-full transition-all duration-300"
                  style={{ width: `${uploadProgress}%` }}
                />
              </div>
            </div>
          )}

          <div className="flex justify-end space-x-4">
            <button
              type="button"
              onClick={() => setShowUploadModal(false)}
              className="px-4 py-2 bg-gray-300 text-gray-800 rounded hover:bg-gray-400"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={uploadProgress !== null}
              className="px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700 disabled:opacity-50"
            >
              Upload
            </button>
          </div>
        </form>
      </div>
    </div>
  );

  if (loading && essaysList.length === 0) {
    return (
      <div className="flex justify-center items-center h-64">
        <div className="text-gray-600">Loading essays...</div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex justify-between items-center">
        <h1 className="text-3xl font-bold text-gray-900">Essays</h1>
        <div className="flex space-x-3">
          {/* <button
            onClick={() => handleExport('csv')}
            className="bg-green-600 text-white px-4 py-2 rounded hover:bg-green-700 flex items-center"
          >
            <ArrowDownTrayIcon className="h-5 w-5 mr-2" />
            Export CSV
          </button>
          <button
            onClick={() => handleExport('excel')}
            className="bg-green-600 text-white px-4 py-2 rounded hover:bg-green-700 flex items-center"
          >
            <ArrowDownTrayIcon className="h-5 w-5 mr-2" />
            Export Excel
          </button> */}
          <button
            onClick={() => fetchData()}
            className="bg-gray-500 text-white px-4 py-2 rounded hover:bg-gray-600 flex items-center"
          >
            <ArrowPathIcon className="h-5 w-5 mr-2" />
            Refresh
          </button>
          {/* <Link
            to="/essays/batch"
            className="bg-purple-600 text-white px-4 py-2 rounded hover:bg-purple-700 flex items-center"
          >
            <ArrowPathIcon className="h-5 w-5 mr-2" />
            Batch Process
          </Link> */}
          <button
            onClick={() => setShowUploadModal(true)}
            className="bg-blue-600 text-white px-4 py-2 rounded hover:bg-blue-700 flex items-center"
          >
            <ArrowUpTrayIcon className="h-5 w-5 mr-2" />
            Upload Essay
          </button>
        </div>
      </div>

      {/* Success Message */}
      {success && (
        <div className="bg-green-100 border border-green-400 text-green-700 px-4 py-3 rounded">
          {success}
        </div>
      )}

      {/* Error Message */}
      {error && (
        <div className="bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded">
          {error}
        </div>
      )}

      {/* Batch Actions */}
      {selectedEssays.length > 0 && (
        <div className="bg-blue-50 border border-blue-200 rounded-lg p-4 flex justify-between items-center">
          <span className="text-blue-700">
            {selectedEssays.length} essay(s) selected
          </span>
          <button
            onClick={handleBatchExport}
            className="bg-blue-600 text-white px-4 py-2 rounded hover:bg-blue-700 text-sm"
          >
            Export Selected
          </button>
        </div>
      )}

      {/* Filters */}
      <div className="bg-white rounded-lg shadow p-4">
        <div className="flex flex-wrap gap-4 items-center">
          <div className="flex items-center space-x-2">
            <FunnelIcon className="h-5 w-5 text-gray-400" />
            <select
              value={filter}
              onChange={(e) => setFilter(e.target.value)}
              className="border border-gray-300 rounded px-3 py-2 focus:outline-none focus:border-blue-500"
            >
              <option value="all">All Essays</option>
              <option value="graded">Graded</option>
              <option value="uploaded">Pending</option>
              <option value="processing">Processing</option>
              <option value="failed">Failed</option>
            </select>
          </div>
          
          <div className="flex-1">
            <input
              type="text"
              placeholder="Search by filename..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded focus:outline-none focus:border-blue-500"
            />
          </div>
        </div>
      </div>

      {/* Essays Table */}
      <div className="bg-white rounded-lg shadow overflow-hidden">
        <table className="min-w-full divide-y divide-gray-200">
          <thead className="bg-gray-50">
            <tr>
              <th className="px-6 py-3 text-left">
                <input
                  type="checkbox"
                  checked={selectedEssays.length === filteredEssays.length && filteredEssays.length > 0}
                  onChange={handleSelectAll}
                  className="rounded border-gray-300"
                />
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                File
              </th>
              {/* <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Rubric
              </th> */}
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Status
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Score
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Uploaded
              </th>
              <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">
                Actions
              </th>
            </tr>
          </thead>
          <tbody className="bg-white divide-y divide-gray-200">
            {filteredEssays.length === 0 ? (
              <tr>
                <td colSpan="7" className="px-6 py-8 text-center text-gray-500">
                  No essays found
                </td>
              </tr>
            ) : (
              filteredEssays.map((essay) => (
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
                      {getStatusIcon(essay.status)}
                      <span className="ml-2 text-sm text-gray-900">
                        {essay.filename}
                      </span>
                    </div>
                  </td>
                  {/* <td className="px-6 py-4 text-sm text-gray-500">
                    {getRubricName(essay.rubric_id)}
                  </td> */}
                  <td className="px-6 py-4">
                    <span className={`px-2 py-1 text-xs rounded-full ${
                      essay.status === 'graded' ? 'bg-green-100 text-green-800' :
                      essay.status === 'processing' ? 'bg-yellow-100 text-yellow-800 animate-pulse' :
                      essay.status === 'failed' ? 'bg-red-100 text-red-800' :
                      'bg-gray-100 text-gray-800'
                    }`}>
                      {essay.status === 'processing' ? 'Processing...' : essay.status}
                    </span>
                  </td>
                  <td className="px-6 py-4 text-sm font-medium">
                    {essay.total_score ? (
                      <span className="text-blue-600">{essay.total_score.toFixed(1)}%</span>
                    ) : (
                      <span className="text-gray-400">-</span>
                    )}
                  </td>
                  <td className="px-6 py-4 text-sm text-gray-500">
                    {new Date(essay.uploaded_at).toLocaleDateString()}
                  </td>
                  <td className="px-6 py-4 text-right text-sm font-medium space-x-3">
                    {essay.status === 'uploaded' && (
                      <button
                        onClick={() => handleProcess(essay.id)}
                        disabled={processingId === essay.id}
                        className={`text-green-600 hover:text-green-900 font-medium ${
                          processingId === essay.id ? 'opacity-50 cursor-not-allowed' : ''
                        }`}
                      >
                        {processingId === essay.id ? (
                          <span className="flex items-center">
                            <svg className="animate-spin h-4 w-4 mr-1" viewBox="0 0 24 24">
                              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
                              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                            </svg>
                            Grading...
                          </span>
                        ) : (
                          'Grade Now'
                        )}
                      </button>
                    )}
                    <Link
                      to={`/essays/${essay.id}`}
                      className="text-blue-600 hover:text-blue-900"
                    >
                      View
                    </Link>
                    <button
                      onClick={() => handleDelete(essay.id)}
                      className="text-red-600 hover:text-red-900"
                    >
                      Delete
                    </button>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {/* Stats Footer */}
      <div className="bg-white rounded-lg shadow p-4 text-sm text-gray-600">
        <div className="flex space-x-6">
          <span>Total: {essaysList.length}</span>
          <span>Graded: {essaysList.filter(e => e.status === 'graded').length}</span>
          <span>Pending: {essaysList.filter(e => e.status === 'uploaded' || e.status === 'processing').length}</span>
          <span>Failed: {essaysList.filter(e => e.status === 'failed').length}</span>
        </div>
      </div>

      {showUploadModal && <UploadModal />}
    </div>
  );
};

export default Essays;