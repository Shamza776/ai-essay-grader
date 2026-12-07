import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { rubrics } from '../../services/api';
import RubricForm from './RubricForm';
import { modeBadge } from './rubricModes';
import {
  PencilIcon,
  TrashIcon,
  PlusIcon,
  DocumentDuplicateIcon,
} from '@heroicons/react/24/outline';

const Rubrics = () => {
  const [rubricsList, setRubricsList] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [showDeleteModal, setShowDeleteModal] = useState(false);
  const [selectedRubric, setSelectedRubric] = useState(null);
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState(null);

  useEffect(() => {
    fetchRubrics();
  }, []);

  const fetchRubrics = async () => {
    try {
      setLoading(true);
      const response = await rubrics.getAll();
      setRubricsList(response.data || []);
      setError(null);
    } catch (err) {
      setError('Failed to load rubrics');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const errorText = (err, fallback) => {
    const detail = err?.response?.data?.detail;
    if (Array.isArray(detail)) return detail.map((d) => d.msg?.replace(/^Value error, /, '')).join(' ');
    return typeof detail === 'string' ? detail : fallback;
  };

  const saveRubric = async (rubricData) => {
    try {
      setSaving(true);
      setFormError(null);
      if (selectedRubric) {
        await rubrics.update(selectedRubric.id, rubricData);
      } else {
        await rubrics.create(rubricData);
      }
      setShowCreateModal(false);
      setSelectedRubric(null);
      fetchRubrics();
    } catch (err) {
      setFormError(errorText(err, 'Failed to save rubric'));
    } finally {
      setSaving(false);
    }
  };

  const handleEdit = (rubric) => {
    setSelectedRubric(rubric);
    setFormError(null);
    setShowCreateModal(true);
  };

  const handleDelete = async () => {
    if (!selectedRubric) return;
    
    try {
      setLoading(true);
      await rubrics.delete(selectedRubric.id);
      setShowDeleteModal(false);
      setSelectedRubric(null);
      fetchRubrics();
    } catch (err) {
      setError('Failed to delete rubric');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleDuplicate = async (rubric) => {
    try {
      setLoading(true);
      const { title, description, criteria, model_answer, grading_mode } = rubric;
      const duplicateData = { title: `${title} (Copy)`, description, criteria, model_answer, grading_mode };
      await rubrics.create(duplicateData);
      fetchRubrics();
    } catch (err) {
      setError('Failed to duplicate rubric');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const resetForm = () => {
    setSelectedRubric(null);
    setFormError(null);
  };

  const DeleteModal = () => (
    <div className="fixed inset-0 bg-gray-600 bg-opacity-50 overflow-y-auto h-full w-full z-50">
      <div className="relative top-20 mx-auto p-5 border w-96 shadow-lg rounded-md bg-white">
        <div className="mt-3 text-center">
          <h3 className="text-lg leading-6 font-medium text-gray-900">Delete Rubric</h3>
          <div className="mt-2 px-7 py-3">
            <p className="text-sm text-gray-500">
              Are you sure you want to delete "{selectedRubric?.title}"? This action cannot be undone.
            </p>
          </div>
          <div className="flex justify-center space-x-4 px-4 py-3">
            <button
              onClick={() => setShowDeleteModal(false)}
              className="px-4 py-2 bg-gray-300 text-gray-800 rounded hover:bg-gray-400"
            >
              Cancel
            </button>
            <button
              onClick={handleDelete}
              className="px-4 py-2 bg-red-600 text-white rounded hover:bg-red-700"
            >
              Delete
            </button>
          </div>
        </div>
      </div>
    </div>
  );

  if (loading && rubricsList.length === 0) {
    return (
      <div className="flex justify-center items-center h-64">
        <div className="text-gray-600">Loading rubrics...</div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <h1 className="text-3xl font-bold text-gray-900">Rubrics</h1>
        <button
          onClick={() => {
            resetForm();
            setShowCreateModal(true);
          }}
          className="bg-blue-600 text-white px-4 py-2 rounded hover:bg-blue-700 flex items-center"
        >
          <PlusIcon className="h-5 w-5 mr-2" />
          New Rubric
        </button>
      </div>

      {error && (
        <div className="bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded">
          {error}
        </div>
      )}

      {rubricsList.length === 0 ? (
        <div className="bg-white rounded-lg shadow p-8 text-center">
          <DocumentDuplicateIcon className="h-16 w-16 text-gray-400 mx-auto mb-4" />
          <h3 className="text-xl font-medium text-gray-900 mb-2">No rubrics yet</h3>
          <p className="text-gray-600 mb-6">
            Create your first rubric to start grading essays
          </p>
          <button
            onClick={() => setShowCreateModal(true)}
            className="bg-blue-600 text-white px-6 py-2 rounded hover:bg-blue-700 inline-flex items-center"
          >
            <PlusIcon className="h-5 w-5 mr-2" />
            Create Rubric
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {rubricsList.map((rubric) => {
            const totalScore = rubric.criteria?.reduce((sum, c) => sum + (c.max_score || 0), 0) || 0;
            
            return (
              <div key={rubric.id} className="bg-white rounded-lg shadow hover:shadow-md transition-shadow">
                <div className="p-6">
                  <div className="flex justify-between items-start mb-4">
                    <div>
                      <h3 className="text-xl font-semibold text-gray-900">{rubric.title}</h3>
                      <p className="text-sm text-gray-600 mt-1">{rubric.description}</p>
                    </div>
                    <span className="px-2 py-1 text-xs rounded-full bg-blue-100 text-blue-800">
                      {modeBadge(rubric.grading_mode)}
                    </span>
                  </div>

                  <div className="space-y-2 mb-4">
                    {rubric.criteria?.map((c, idx) => (
                      <div key={idx} className="flex justify-between text-sm">
                        <span className="text-gray-600">{c.criterion}</span>
                        <span className="font-medium">{c.max_score} pts</span>
                      </div>
                    ))}
                  </div>

                  <div className="flex justify-between items-center pt-4 border-t">
                    <div>
                      <span className="text-sm text-gray-600">Total:</span>
                      <span className="ml-2 font-bold text-blue-600">{totalScore} pts</span>
                    </div>
                    <div className="flex space-x-3">
                      <button
                        onClick={() => handleDuplicate(rubric)}
                        className="text-gray-600 hover:text-gray-900"
                        title="Duplicate"
                      >
                        <DocumentDuplicateIcon className="h-5 w-5" />
                      </button>
                      <button
                        onClick={() => handleEdit(rubric)}
                        className="text-blue-600 hover:text-blue-800"
                        title="Edit"
                      >
                        <PencilIcon className="h-5 w-5" />
                      </button>
                      <button
                        onClick={() => {
                          setSelectedRubric(rubric);
                          setShowDeleteModal(true);
                        }}
                        className="text-red-600 hover:text-red-800"
                        title="Delete"
                      >
                        <TrashIcon className="h-5 w-5" />
                      </button>
                    </div>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {showDeleteModal && <DeleteModal />}
      {showCreateModal && (
        <RubricForm
          rubric={selectedRubric}
          saving={saving}
          error={formError}
          onCancel={() => { setShowCreateModal(false); resetForm(); }}
          onSave={saveRubric}
        />
      )}
    </div>
  );
};

export default Rubrics;