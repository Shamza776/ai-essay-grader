import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { essays, rubrics } from '../../services/api';
import {
  ArrowLeftIcon,
  DocumentTextIcon,
  ChatBubbleLeftRightIcon,
} from '@heroicons/react/24/outline';

const EssayDetail = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const [essay, setEssay] = useState(null);
  const [rubric, setRubric] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [showFeedback, setShowFeedback] = useState(true);

  useEffect(() => {
    fetchEssayDetails();
  }, [id]);

  const fetchEssayDetails = async () => {
    try {
      setLoading(true);
      const essayRes = await essays.getOne(id);
      setEssay(essayRes.data);
      
      if (essayRes.data.rubric_id) {
        const rubricRes = await rubrics.getOne(essayRes.data.rubric_id);
        setRubric(rubricRes.data);
      }
      
      setError(null);
    } catch (err) {
      setError('Failed to load essay details');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleProcess = async () => {
    try {
      await essays.process(id);
      fetchEssayDetails();
    } catch (err) {
      setError('Failed to process essay');
    }
  };

  if (loading) {
    return (
      <div className="flex justify-center items-center h-64">
        <div className="text-gray-600">Loading essay details...</div>
      </div>
    );
  }

  if (error || !essay) {
    return (
      <div className="bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded">
        {error || 'Essay not found'}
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
        <h1 className="text-3xl font-bold text-gray-900">Essay Details</h1>
      </div>

      {/* Main Content */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Column - Essay Info */}
        <div className="lg:col-span-2 space-y-6">
          {/* Essay Metadata */}
          <div className="bg-white rounded-lg shadow p-6">
            <h2 className="text-xl font-semibold mb-4">Essay Information</h2>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <p className="text-sm text-gray-600">Filename</p>
                <p className="font-medium">{essay.filename}</p>
              </div>
              <div>
                <p className="text-sm text-gray-600">Status</p>
                <span className={`px-2 py-1 text-xs rounded-full ${
                  essay.status === 'graded' ? 'bg-green-100 text-green-800' :
                  essay.status === 'processing' ? 'bg-yellow-100 text-yellow-800' :
                  'bg-gray-100 text-gray-800'
                }`}>
                  {essay.status}
                </span>
              </div>
              <div>
                <p className="text-sm text-gray-600">Uploaded</p>
                <p>{new Date(essay.uploaded_at).toLocaleString()}</p>
              </div>
              {essay.graded_at && (
                <div>
                  <p className="text-sm text-gray-600">Graded</p>
                  <p>{new Date(essay.graded_at).toLocaleString()}</p>
                </div>
              )}
            </div>
            
            {essay.status === 'uploaded' && (
              <button
                onClick={handleProcess}
                className="mt-4 bg-blue-600 text-white px-4 py-2 rounded hover:bg-blue-700"
              >
                Process Essay
              </button>
            )}
          </div>

          {/* Extracted Text */}
          <div className="bg-white rounded-lg shadow p-6">
            <h2 className="text-xl font-semibold mb-4 flex items-center">
              <DocumentTextIcon className="h-5 w-5 mr-2 text-gray-600" />
              Extracted Text
            </h2>
            <div className="bg-gray-50 p-4 rounded max-h-96 overflow-y-auto">
              <pre className="text-sm whitespace-pre-wrap font-sans">
                {essay.extracted_text || 'No text extracted yet.'}
              </pre>
            </div>
          </div>
        </div>

        {/* Right Column - Scores & Feedback */}
        <div className="space-y-6">
          {/* Score Card */}
          <div className="bg-white rounded-lg shadow p-6">
            <h2 className="text-xl font-semibold mb-4">Score</h2>
            {essay.total_score ? (
              <div className="text-center">
                <div className="text-5xl font-bold text-blue-600">
                  {essay.total_score.toFixed(1)}%
                </div>
                <p className="text-gray-600 mt-2">Total Score</p>
              </div>
            ) : (
              <p className="text-gray-500 text-center py-4">
                Not graded yet
              </p>
            )}
          </div>

          {/* Criteria Scores */}
          {essay.criteria_scores && essay.criteria_scores.length > 0 && (
            <div className="bg-white rounded-lg shadow p-6">
              <h2 className="text-xl font-semibold mb-4">Criteria Breakdown</h2>
              <div className="space-y-4">
                {essay.criteria_scores.map((criterion, index) => (
                  <div key={index}>
                    <div className="flex justify-between text-sm mb-1">
                      <span className="text-gray-700">{criterion.criterion}</span>
                      <span className="font-medium">
                        {criterion.score}/{criterion.max_score}
                      </span>
                    </div>
                    <div className="h-2 bg-gray-200 rounded-full overflow-hidden">
                      <div 
                        className="h-full bg-green-500 rounded-full"
                        style={{ width: `${(criterion.score / criterion.max_score) * 100}%` }}
                      />
                    </div>
                    {criterion.similarity && (
                      <p className="text-xs text-gray-500 mt-1">
                        Similarity: {(criterion.similarity * 100).toFixed(1)}%
                      </p>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Feedback */}
          {essay.feedback && (
            <div className="bg-white rounded-lg shadow p-6">
              <h2 className="text-xl font-semibold mb-4 flex items-center">
                <ChatBubbleLeftRightIcon className="h-5 w-5 mr-2 text-gray-600" />
                Feedback
              </h2>
              <div className="bg-blue-50 p-4 rounded">
                <p className="text-gray-800 whitespace-pre-wrap">
                  {essay.feedback}
                </p>
              </div>
            </div>
          )}

          {/* Rubric Info */}
          {rubric && (
            <div className="bg-white rounded-lg shadow p-6">
              <h2 className="text-xl font-semibold mb-4">Rubric Used</h2>
              <p className="font-medium text-blue-600">{rubric.title}</p>
              <p className="text-sm text-gray-600 mt-2">{rubric.description}</p>
              <div className="mt-3 text-xs text-gray-500">
                Mode: {rubric.grading_mode === 'model_answer' ? 'Model Answer' : 'AI Assessment'}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default EssayDetail;