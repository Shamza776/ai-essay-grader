import React, { useState, useEffect, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { essays, rubrics } from '../../services/api';
import { modeBadge } from '../rubrics/rubricModes';
import {
  ArrowLeftIcon,
  DocumentTextIcon,
  ChatBubbleLeftRightIcon,
  ExclamationTriangleIcon,
  CheckBadgeIcon,
  ShieldCheckIcon,
} from '@heroicons/react/24/outline';

const fmt = (n) => (n === null || n === undefined ? '–' : Number(n).toFixed(1).replace(/\.0$/, ''));

const CriterionCard = ({ c }) => {
  const pct = c.max_score ? (c.score / c.max_score) * 100 : 0;
  const hasAi = Array.isArray(c.pass_scores);
  return (
    <div className="border border-gray-200 rounded p-4">
      <div className="flex justify-between items-baseline">
        <span className="font-medium text-gray-900">{c.criterion}</span>
        <span className="font-semibold">
          {fmt(c.score)}/{fmt(c.max_score)}
          {c.teacher_override && <span className="ml-2 text-xs text-purple-700 bg-purple-100 px-2 py-0.5 rounded">Teacher</span>}
        </span>
      </div>
      <div className="h-2 bg-gray-200 rounded-full overflow-hidden mt-2">
        <div className="h-full bg-blue-600 rounded-full" style={{ width: `${Math.min(pct, 100)}%` }} />
      </div>

      <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-gray-600 mt-2">
        {hasAi && <span>AI passes: {c.pass_scores.map(fmt).join(', ')}</span>}
        {c.scheme_score !== undefined && c.scheme_score !== null && <span>Marking scheme: {fmt(c.scheme_score)}</span>}
        {c.level && <span>Level: {c.level}</span>}
      </div>

      {c.justification && <p className="text-sm text-gray-700 mt-2">{c.justification}</p>}

      {c.evidence?.length > 0 && (
        <ul className="mt-2 space-y-1">
          {c.evidence.map((q, i) => {
            const unverified = c.unverified_evidence?.includes(q);
            return (
              <li key={i} className={`text-sm border-l-4 pl-2 italic ${unverified ? 'border-red-400 text-red-700' : 'border-blue-300 text-gray-700'}`}>
                "{q}"{unverified && <span className="not-italic text-xs ml-1">(not found in essay)</span>}
              </li>
            );
          })}
        </ul>
      )}

      {(c.missing_keywords?.length > 0 || c.missed_points?.length > 0) && (
        <p className="text-xs text-gray-600 mt-2">
          Not found: {[...(c.missing_keywords || []), ...(c.missed_points || [])].map((k) => k.replaceAll('|', ' / ')).join('; ')}
        </p>
      )}
    </div>
  );
};

const ReviewPanel = ({ essay, onSaved }) => {
  const [scores, setScores] = useState(() => Object.fromEntries(essay.criteria_scores.map((c) => [c.criterion, c.score])));
  const [feedback, setFeedback] = useState(essay.feedback || '');
  const [comment, setComment] = useState(essay.teacher_comment || '');
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState(null);

  const total = essay.criteria_scores.reduce((s, c) => s + (Number(scores[c.criterion]) || 0), 0);

  const save = async (approve) => {
    try {
      setSaving(true);
      setError(null);
      const res = await essays.review(essay.id, {
        criteria_scores: essay.criteria_scores.map((c) => ({ criterion: c.criterion, score: Number(scores[c.criterion]) || 0 })),
        feedback,
        teacher_comment: comment,
        approve,
      });
      onSaved(res.data);
    } catch (err) {
      setError(err?.response?.data?.detail || 'Failed to save review');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="bg-white rounded-lg shadow p-6">
      <h2 className="text-xl font-semibold mb-1">Teacher review</h2>
      <p className="text-sm text-gray-600 mb-4">The AI and marking scheme only propose a grade. You confirm or change it.</p>
      {error && <div className="bg-red-50 text-red-700 px-3 py-2 rounded mb-3 text-sm">{String(error)}</div>}
      <div className="space-y-2">
        {essay.criteria_scores.map((c) => (
          <label key={c.criterion} className="flex items-center justify-between gap-2 text-sm">
            <span className="text-gray-700">{c.criterion}</span>
            <span className="flex items-center gap-1">
              <input
                type="number"
                min="0"
                max={c.max_score}
                step="0.5"
                value={scores[c.criterion]}
                onChange={(e) => setScores((s) => ({ ...s, [c.criterion]: e.target.value }))}
                className="w-20 px-2 py-1 border border-gray-300 rounded text-right"
              />
              <span className="text-gray-500">/ {fmt(c.max_score)}</span>
            </span>
          </label>
        ))}
        <div className="flex justify-between text-sm font-semibold pt-2 border-t">
          <span>Total</span>
          <span>{fmt(total)}</span>
        </div>
      </div>
      <label className="block text-sm font-medium text-gray-700 mt-4 mb-1">Feedback to student</label>
      <textarea rows="4" value={feedback} onChange={(e) => setFeedback(e.target.value)} className="w-full px-3 py-2 border border-gray-300 rounded text-sm" />
      <label className="block text-sm font-medium text-gray-700 mt-3 mb-1">Private note (not shown to student)</label>
      <textarea rows="2" value={comment} onChange={(e) => setComment(e.target.value)} className="w-full px-3 py-2 border border-gray-300 rounded text-sm" />
      <div className="flex gap-2 mt-4">
        <button disabled={saving} onClick={() => save(true)} className="flex-1 bg-green-600 text-white px-3 py-2 rounded hover:bg-green-700 disabled:opacity-50">
          {essay.reviewed_at ? 'Save and keep approved' : 'Approve grade'}
        </button>
        {!essay.reviewed_at && (
          <button disabled={saving} onClick={() => save(false)} className="px-3 py-2 bg-gray-200 rounded hover:bg-gray-300 disabled:opacity-50">
            Save draft
          </button>
        )}
      </div>
    </div>
  );
};

const EssayDetail = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const [essay, setEssay] = useState(null);
  const [rubric, setRubric] = useState(null);
  const [loading, setLoading] = useState(true);
  const [processing, setProcessing] = useState(false);
  const [error, setError] = useState(null);

  const fetchEssayDetails = useCallback(async () => {
    try {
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
  }, [id]);

  useEffect(() => {
    fetchEssayDetails();
  }, [fetchEssayDetails]);

  const handleProcess = async () => {
    try {
      setProcessing(true);
      await essays.process(id);
    } catch (err) {
      setError(err?.response?.data?.detail || 'Failed to process essay');
    } finally {
      setProcessing(false);
      fetchEssayDetails();
    }
  };

  if (loading) {
    return <div className="flex justify-center items-center h-64 text-gray-600">Loading essay details...</div>;
  }

  if (!essay) {
    return <div className="bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded">{error || 'Essay not found'}</div>;
  }

  const graded = essay.status === 'graded' && essay.criteria_scores?.length > 0;
  const maxTotal = graded ? essay.criteria_scores.reduce((s, c) => s + (c.max_score || 0), 0) : 0;
  const proposed = essay.grading_details?.proposed_total;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div className="flex items-center space-x-4">
          <button onClick={() => navigate('/essays')} className="p-2 hover:bg-gray-100 rounded" aria-label="Back to essays">
            <ArrowLeftIcon className="h-5 w-5 text-gray-600" />
          </button>
          <div>
            <h1 className="text-2xl font-bold text-gray-900">{essay.filename}</h1>
            <p className="text-sm text-gray-600">
              {rubric?.title} · {modeBadge(essay.grading_mode || rubric?.grading_mode)} grading · uploaded {new Date(essay.uploaded_at).toLocaleString()}
            </p>
          </div>
        </div>
        {essay.status !== 'processing' && (
          <button onClick={handleProcess} disabled={processing} className="bg-blue-600 text-white px-4 py-2 rounded hover:bg-blue-700 disabled:opacity-50">
            {processing ? 'Grading...' : essay.status === 'uploaded' ? 'Grade essay' : 'Re-grade'}
          </button>
        )}
      </div>

      {error && <div className="bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded">{String(error)}</div>}
      {essay.status === 'failed' && essay.error_message && (
        <div className="bg-red-50 border border-red-300 text-red-700 px-4 py-3 rounded text-sm">Grading failed: {essay.error_message}</div>
      )}

      {graded && essay.needs_review && (
        <div className="bg-amber-50 border border-amber-300 rounded p-4">
          <p className="font-semibold text-amber-900 flex items-center">
            <ExclamationTriangleIcon className="h-5 w-5 mr-2" /> Needs your review
          </p>
          <ul className="list-disc ml-7 mt-2 text-sm text-amber-900 space-y-1">
            {(essay.review_reasons || []).map((r, i) => <li key={i}>{r}</li>)}
          </ul>
        </div>
      )}
      {graded && essay.reviewed_at && (
        <div className="bg-green-50 border border-green-300 rounded p-3 text-sm text-green-900 flex items-center">
          <CheckBadgeIcon className="h-5 w-5 mr-2" /> Approved by teacher on {new Date(essay.reviewed_at).toLocaleString()}
          {proposed !== undefined && proposed !== essay.total_score && <span className="ml-2">(proposed score was {fmt(proposed)})</span>}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-6">
          {graded && (
            <div className="bg-white rounded-lg shadow p-6">
              <div className="flex justify-between items-baseline mb-4">
                <h2 className="text-xl font-semibold">Scores</h2>
                <span className="text-3xl font-bold text-blue-600">
                  {fmt(essay.total_score)}<span className="text-lg text-gray-500"> / {fmt(maxTotal)}</span>
                </span>
              </div>
              <div className="space-y-3">
                {essay.criteria_scores.map((c, i) => <CriterionCard key={i} c={c} />)}
              </div>
            </div>
          )}

          {essay.feedback && (
            <div className="bg-white rounded-lg shadow p-6">
              <h2 className="text-xl font-semibold mb-3 flex items-center">
                <ChatBubbleLeftRightIcon className="h-5 w-5 mr-2 text-gray-600" /> Feedback
              </h2>
              <p className="text-gray-800 whitespace-pre-wrap bg-blue-50 p-4 rounded">{essay.feedback}</p>
            </div>
          )}

          <div className="bg-white rounded-lg shadow p-6">
            <h2 className="text-xl font-semibold mb-3 flex items-center">
              <DocumentTextIcon className="h-5 w-5 mr-2 text-gray-600" /> Essay text
            </h2>
            <pre className="text-sm whitespace-pre-wrap font-sans bg-gray-50 p-4 rounded max-h-96 overflow-y-auto">
              {essay.extracted_text || 'No text extracted yet.'}
            </pre>
          </div>
        </div>

        <div className="space-y-6">
          {graded && <ReviewPanel key={essay.reviewed_at || 'draft'} essay={essay} onSaved={setEssay} />}

          {graded && essay.grading_mode !== 'scheme' && (
            <div className="bg-white rounded-lg shadow p-6 text-sm text-gray-700">
              <h2 className="text-base font-semibold mb-2 flex items-center">
                <ShieldCheckIcon className="h-5 w-5 mr-2 text-gray-600" /> Fairness safeguards
              </h2>
              <ul className="list-disc ml-5 space-y-1">
                <li>Names, admission numbers, emails and phone numbers were removed before the AI saw the essay.</li>
                <li>Graded only against this rubric's criteria and level descriptors.</li>
                <li>{essay.grading_details?.ai?.passes_completed || 0} independent AI passes; the middle score is used.</li>
                <li>Every score cites the essay; quotes not found in the text are flagged.</li>
                {essay.grading_mode === 'hybrid' && <li>Compared with your marking scheme; large gaps are flagged.</li>}
              </ul>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default EssayDetail;
