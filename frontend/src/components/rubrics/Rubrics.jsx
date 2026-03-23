import React, { useState, useEffect, useCallback } from 'react';
import { Link } from 'react-router-dom';
import { rubrics } from '../../services/api';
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
  const [formData, setFormData] = useState({
  title: '',
  description: '',
  criteria: [{ criterion: '', max_score: 0 }],
  model_answer: '',
  grading_mode: 'ai'  // Change from grading_model to grading_mode
});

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

  const handleInputChange = useCallback((e) => {
  const { name, value } = e.target;
  setFormData(prev => ({
    ...prev,
    [name]: value
  }));
}, []);

  const handleCriterionChange = useCallback((index, field, value) => {
  setFormData(prev => {
    const updatedCriteria = [...prev.criteria];
    updatedCriteria[index][field] = field === 'max_score' ? parseInt(value) || 0 : value;
    return {
      ...prev,
      criteria: updatedCriteria
    };
  });
}, []);

  const addCriterion = () => {
    setFormData(prev => ({
      ...prev,
      criteria: [...prev.criteria, { criterion: '', max_score: 0 }]
    }));
  };

  const removeCriterion = (index) => {
    if (formData.criteria.length > 1) {
      const updatedCriteria = formData.criteria.filter((_, i) => i !== index);
      setFormData(prev => ({
        ...prev,
        criteria: updatedCriteria
      }));
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      setLoading(true);
      
      // Calculate total max score (optional, just for display)
      const totalMaxScore = formData.criteria.reduce((sum, c) => sum + (c.max_score || 0), 0);
      
      const rubricData = {
  title: formData.title,
  description: formData.description,
  criteria: formData.criteria.filter(c => c.criterion.trim() !== ''),
  model_answer: formData.model_answer,
  grading_mode: formData.grading_mode  // Change grading_model to grading_mode
};
      
      if (selectedRubric) {
        await rubrics.update(selectedRubric.id, rubricData);
      } else {
        await rubrics.create(rubricData);
      }
      
      setShowCreateModal(false);
      resetForm();
      fetchRubrics();
    } catch (err) {
      setError('Failed to save rubric');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleEdit = (rubric) => {
    setSelectedRubric(rubric);
    setFormData({
      title: rubric.title || '',
      description: rubric.description || '',
      criteria: rubric.criteria || [{ criterion: '', max_score: 0 }],
      model_answer: rubric.model_answer || '',
      grading_mode: rubric.grading_mode || 'ai'
    });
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
      const duplicateData = {
        ...rubric,
        title: `${rubric.title} (Copy)`,
        id: undefined
      };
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
    setFormData({
      title: '',
      description: '',
      criteria: [{ criterion: '', max_score: 0 }],
      model_answer: '',
      grading_mode: 'ai'
    });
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

  const CreateEditModal = () => (
    <div className="fixed inset-0 bg-gray-600 bg-opacity-50 overflow-y-auto h-full w-full z-50">
      <div className="relative top-20 mx-auto p-5 border w-[600px] shadow-lg rounded-md bg-white max-h-[80vh] overflow-y-auto">
        <h3 className="text-lg leading-6 font-medium text-gray-900 mb-4">
          {selectedRubric ? 'Edit Rubric' : 'Create New Rubric'}
        </h3>
        
        <form onSubmit={handleSubmit}>
          <div className="mb-4">
            <label className="block text-gray-700 text-sm font-bold mb-2">
              Title *
            </label>
            <input
              type="text"
              name="title"
              value={formData.title}
              onChange={handleInputChange}
              className="w-full px-3 py-2 border border-gray-300 rounded focus:outline-none focus:border-blue-500"
              required
            />
          </div>

          <div className="mb-4">
            <label className="block text-gray-700 text-sm font-bold mb-2">
              Description
            </label>
            <textarea
              name="description"
              value={formData.description}
              onChange={handleInputChange}
              rows="3"
              className="w-full px-3 py-2 border border-gray-300 rounded focus:outline-none focus:border-blue-500"
            />
          </div>

          <div className="mb-4">
            <label className="block text-gray-700 text-sm font-bold mb-2">
              Grading Mode
            </label>
            <select
  name="grading_mode"  // Change from grading_model to grading_mode
  value={formData.grading_mode}
  onChange={handleInputChange}
  className="w-full px-3 py-2 border border-gray-300 rounded focus:outline-none focus:border-blue-500"
>
  <option value="ai">AI Assessment (Use AI's knowledge)</option>
  <option value="model_answer">Model Answer (Compare with model answer)</option>
</select>
          </div>

          <div className="mb-4">
            <div className="flex justify-between items-center mb-2">
              <label className="block text-gray-700 text-sm font-bold">
                Criteria *
              </label>
              <button
                type="button"
                onClick={addCriterion}
                className="text-blue-600 hover:text-blue-800 text-sm flex items-center"
              >
                <PlusIcon className="h-4 w-4 mr-1" />
                Add Criterion
              </button>
            </div>
            
            {formData.criteria.map((criterion, index) => (
              <div key={index} className="flex space-x-2 mb-2">
                <input
                  type="text"
                  value={criterion.criterion}
                  onChange={(e) => handleCriterionChange(index, 'criterion', e.target.value)}
                  placeholder="Criterion name"
                  className="flex-1 px-3 py-2 border border-gray-300 rounded focus:outline-none focus:border-blue-500"
                  required
                />
                <input
                  type="number"
                  value={criterion.max_score}
                  onChange={(e) => handleCriterionChange(index, 'max_score', e.target.value)}
                  placeholder="Max score"
                  className="w-24 px-3 py-2 border border-gray-300 rounded focus:outline-none focus:border-blue-500"
                  required
                  min="0"
                />
                {formData.criteria.length > 1 && (
                  <button
                    type="button"
                    onClick={() => removeCriterion(index)}
                    className="text-red-600 hover:text-red-800 px-2"
                  >
                    ×
                  </button>
                )}
              </div>
            ))}
          </div>

          {formData.grading_mode === 'model_answer' && (
            <div className="mb-4">
              <label className="block text-gray-700 text-sm font-bold mb-2">
                Model Answer
              </label>
              <textarea
                name="model_answer"
                value={formData.model_answer}
                onChange={handleInputChange}
                rows="5"
                className="w-full px-3 py-2 border border-gray-300 rounded focus:outline-none focus:border-blue-500"
                placeholder="Enter the ideal answer that essays will be compared against..."
              />
            </div>
          )}

          <div className="flex justify-end space-x-4 pt-4 border-t">
            <button
              type="button"
              onClick={() => {
                setShowCreateModal(false);
                resetForm();
              }}
              className="px-4 py-2 bg-gray-300 text-gray-800 rounded hover:bg-gray-400"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={loading}
              className="px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700 disabled:opacity-50"
            >
              {loading ? 'Saving...' : (selectedRubric ? 'Update' : 'Create')}
            </button>
          </div>
        </form>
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
                      {rubric.grading_mode === 'model_answer' ? 'Model Answer' : 'AI Mode'}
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
      {showCreateModal && <CreateEditModal />}
    </div>
  );
};

export default Rubrics;