import React, { useState } from 'react';
import { PlusIcon, TrashIcon, ChevronDownIcon, ChevronRightIcon } from '@heroicons/react/24/outline';
import { MODES } from './rubricModes';

const emptyCriterion = () => ({
  criterion: '',
  max_score: 10,
  description: '',
  levels: [],
  keywordsText: '',
  keyPointsText: '',
  open: true,
});

const toFormCriterion = (c) => ({
  criterion: c.criterion || '',
  max_score: c.max_score ?? 10,
  description: c.description || '',
  levels: (c.levels || []).map((l) => ({ ...l })),
  keywordsText: (c.keywords || []).join(', '),
  keyPointsText: (c.key_points || []).join('\n'),
  open: false,
});

const fieldClass = 'px-3 py-2 border border-gray-300 rounded focus:outline-none focus:border-blue-500 text-sm';
const inputClass = `w-full ${fieldClass}`;

const RubricForm = ({ rubric, saving, error, onCancel, onSave }) => {
  const [form, setForm] = useState(() => ({
    title: rubric?.title || '',
    description: rubric?.description || '',
    grading_mode: rubric?.grading_mode === 'model_answer' ? 'scheme' : rubric?.grading_mode || 'hybrid',
    model_answer: rubric?.model_answer || '',
    criteria: rubric?.criteria?.length ? rubric.criteria.map(toFormCriterion) : [emptyCriterion()],
  }));

  const set = (field, value) => setForm((f) => ({ ...f, [field]: value }));
  const setCriterion = (i, patch) =>
    setForm((f) => ({ ...f, criteria: f.criteria.map((c, j) => (j === i ? { ...c, ...patch } : c)) }));
  const setLevel = (i, k, patch) =>
    setCriterion(i, { levels: form.criteria[i].levels.map((l, j) => (j === k ? { ...l, ...patch } : l)) });

  const usesScheme = form.grading_mode !== 'ai';
  const usesAi = form.grading_mode !== 'scheme';

  const handleSubmit = (e) => {
    e.preventDefault();
    const num = (v) => (v === '' || v === null || v === undefined ? null : Number(v));
    onSave({
      title: form.title.trim(),
      description: form.description,
      grading_mode: form.grading_mode,
      model_answer: form.model_answer,
      criteria: form.criteria
        .filter((c) => c.criterion.trim())
        .map((c) => ({
          criterion: c.criterion.trim(),
          max_score: Number(c.max_score) || 0,
          description: c.description || null,
          levels: c.levels
            .filter((l) => l.descriptor?.trim())
            .map((l) => ({ min_score: num(l.min_score), max_score: num(l.max_score), descriptor: l.descriptor.trim() })),
          keywords: c.keywordsText.split(',').map((s) => s.trim()).filter(Boolean),
          key_points: c.keyPointsText.split('\n').map((s) => s.trim()).filter(Boolean),
        })),
    });
  };

  const total = form.criteria.reduce((s, c) => s + (Number(c.max_score) || 0), 0);

  return (
    <div className="fixed inset-0 bg-gray-600 bg-opacity-50 overflow-y-auto h-full w-full z-50">
      <div className="relative top-10 mx-auto p-6 border w-full max-w-3xl shadow-lg rounded-md bg-white mb-10">
        <h3 className="text-lg font-semibold text-gray-900 mb-4">{rubric?.id ? 'Edit rubric' : 'New rubric'}</h3>

        {error && <div className="bg-red-50 border border-red-300 text-red-700 px-3 py-2 rounded mb-4 text-sm">{error}</div>}

        <form onSubmit={handleSubmit} className="space-y-5">
          <div>
            <label className="block text-gray-700 text-sm font-bold mb-1">Title *</label>
            <input className={inputClass} value={form.title} onChange={(e) => set('title', e.target.value)} required />
          </div>

          <div>
            <label className="block text-gray-700 text-sm font-bold mb-1">Question or instructions to students</label>
            <textarea className={inputClass} rows="2" value={form.description} onChange={(e) => set('description', e.target.value)} />
          </div>

          <fieldset>
            <legend className="block text-gray-700 text-sm font-bold mb-2">How should essays be graded?</legend>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
              {MODES.map((m) => (
                <label
                  key={m.value}
                  className={`border rounded p-3 cursor-pointer text-sm ${
                    form.grading_mode === m.value ? 'border-blue-600 bg-blue-50' : 'border-gray-300'
                  }`}
                >
                  <input
                    type="radio"
                    name="grading_mode"
                    value={m.value}
                    checked={form.grading_mode === m.value}
                    onChange={() => set('grading_mode', m.value)}
                    className="mr-2"
                  />
                  <span className="font-medium">{m.label}</span>
                  <p className="text-gray-600 mt-1 text-xs">{m.help}</p>
                </label>
              ))}
            </div>
          </fieldset>

          <div>
            <div className="flex justify-between items-center mb-2">
              <span className="text-gray-700 text-sm font-bold">Criteria * <span className="font-normal text-gray-500">({total} points total)</span></span>
              <button type="button" onClick={() => set('criteria', [...form.criteria, emptyCriterion()])} className="text-blue-600 hover:text-blue-800 text-sm flex items-center">
                <PlusIcon className="h-4 w-4 mr-1" /> Add criterion
              </button>
            </div>

            <div className="space-y-3">
              {form.criteria.map((c, i) => (
                <div key={i} className="border border-gray-200 rounded">
                  <div className="flex items-center gap-2 p-2 bg-gray-50">
                    <button type="button" onClick={() => setCriterion(i, { open: !c.open })} className="text-gray-500" aria-label="Toggle details">
                      {c.open ? <ChevronDownIcon className="h-4 w-4" /> : <ChevronRightIcon className="h-4 w-4" />}
                    </button>
                    <input className={`${fieldClass} flex-1 min-w-0`} placeholder="Criterion name, e.g. Argument" value={c.criterion} onChange={(e) => setCriterion(i, { criterion: e.target.value })} required />
                    <input className={`${fieldClass} w-24 shrink-0`} type="number" min="0.5" step="0.5" value={c.max_score} onChange={(e) => setCriterion(i, { max_score: e.target.value })} required aria-label="Max score" />
                    <span className="text-xs text-gray-500">pts</span>
                    {form.criteria.length > 1 && (
                      <button type="button" onClick={() => set('criteria', form.criteria.filter((_, j) => j !== i))} className="text-red-600 hover:text-red-800" aria-label="Remove criterion">
                        <TrashIcon className="h-4 w-4" />
                      </button>
                    )}
                  </div>

                  {c.open && (
                    <div className="p-3 space-y-3">
                      <input className={inputClass} placeholder="What this criterion assesses (optional)" value={c.description} onChange={(e) => setCriterion(i, { description: e.target.value })} />

                      {usesAi && (
                        <div>
                          <div className="flex justify-between items-center">
                            <span className="text-xs font-semibold text-gray-700">Level descriptors (what each score band means)</span>
                            <button type="button" className="text-blue-600 text-xs" onClick={() => setCriterion(i, { levels: [...c.levels, { min_score: '', max_score: '', descriptor: '' }] })}>
                              + Add level
                            </button>
                          </div>
                          {c.levels.length === 0 && <p className="text-xs text-gray-500 mt-1">Recommended: e.g. 8-10 "Clear thesis argued throughout", 4-7 "Thesis present but uneven", 0-3 "No clear thesis".</p>}
                          {c.levels.map((l, k) => (
                            <div key={k} className="flex gap-2 mt-2">
                              <input className={`${fieldClass} w-20 shrink-0`} type="number" min="0" step="0.5" placeholder="from" value={l.min_score ?? ''} onChange={(e) => setLevel(i, k, { min_score: e.target.value })} />
                              <input className={`${fieldClass} w-20 shrink-0`} type="number" min="0" step="0.5" placeholder="to" value={l.max_score ?? ''} onChange={(e) => setLevel(i, k, { max_score: e.target.value })} />
                              <input className={inputClass} placeholder="Descriptor" value={l.descriptor} onChange={(e) => setLevel(i, k, { descriptor: e.target.value })} />
                              <button type="button" className="text-red-600" onClick={() => setCriterion(i, { levels: c.levels.filter((_, j) => j !== k) })} aria-label="Remove level">×</button>
                            </div>
                          ))}
                        </div>
                      )}

                      {usesScheme && (
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                          <div>
                            <span className="block mb-1 text-xs font-semibold text-gray-700">Keywords (comma-separated; use | for alternatives)</span>
                            <input className={inputClass} placeholder="greenhouse gas, fossil fuel|coal, drought" value={c.keywordsText} onChange={(e) => setCriterion(i, { keywordsText: e.target.value })} />
                          </div>
                          <div>
                            <span className="block mb-1 text-xs font-semibold text-gray-700">Key points (one per line)</span>
                            <textarea className={inputClass} rows="2" placeholder="Burning fossil fuels releases carbon dioxide" value={c.keyPointsText} onChange={(e) => setCriterion(i, { keyPointsText: e.target.value })} />
                          </div>
                        </div>
                      )}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>

          <div>
            <label className="block text-gray-700 text-sm font-bold mb-1">
              Model answer {form.grading_mode === 'scheme' ? '(used as key points for criteria without their own)' : '(optional reference)'}
            </label>
            <textarea className={inputClass} rows="4" value={form.model_answer} onChange={(e) => set('model_answer', e.target.value)} placeholder="The ideal answer. Each sentence becomes a key point the marking scheme looks for." />
          </div>

          <div className="flex justify-end gap-3 pt-4 border-t">
            <button type="button" onClick={onCancel} className="px-4 py-2 bg-gray-200 text-gray-800 rounded hover:bg-gray-300">Cancel</button>
            <button type="submit" disabled={saving} className="px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700 disabled:opacity-50">
              {saving ? 'Saving...' : rubric?.id ? 'Update' : 'Create'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

export default RubricForm;
