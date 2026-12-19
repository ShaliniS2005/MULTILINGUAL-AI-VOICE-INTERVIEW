import { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { Mic, RefreshCw, Sparkles, AlertCircle, CheckCircle2 } from 'lucide-react';
import SidebarLayout from '../components/SidebarLayout';
import api from '../api/client';

export default function QuestionGenerationPage() {
  const { interviewId } = useParams();
  const navigate = useNavigate();

  const [interview, setInterview] = useState(null);
  const [loading, setLoading] = useState(true);
  const [regenerating, setRegenerating] = useState(false);
  const [error, setError] = useState('');

  const generateOrLoad = async (regenerate = false) => {
    if (regenerate) setRegenerating(true);
    else setLoading(true);
    setError('');
    try {
      const { data } = await api.post(`/api/interviews/${interviewId}/generate-questions`, {
        regenerate,
      });
      setInterview(data.interview);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to generate personalized interview questions.');
    } finally {
      setLoading(false);
      setRegenerating(false);
    }
  };

  useEffect(() => {
    generateOrLoad(false);
  }, [interviewId]);

  return (
    <SidebarLayout
      title="AI Personalized Question Generation"
      subtitle="Questions tailored from your uploaded resume, selected job role, and language"
    >
      {loading ? (
        <div className="bg-white rounded-2xl border border-slate-200 p-12 text-center space-y-3">
          <div className="w-10 h-10 mx-auto border-4 border-brand-600 border-t-transparent rounded-full animate-spin" />
          <p className="font-semibold text-slate-800">Generating personalized questions...</p>
          <p className="text-xs text-slate-500">
            Analyzing your resume skills, projects, target role, and language preferences.
          </p>
        </div>
      ) : error ? (
        <div className="bg-rose-50 border border-rose-200 rounded-2xl p-6 text-rose-700 text-sm flex items-center gap-2">
          <AlertCircle className="w-5 h-5 shrink-0" />
          <span>{error}</span>
        </div>
      ) : (
        <div className="space-y-6">
          <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
            <div>
              <div className="flex items-center gap-2 text-emerald-700 text-xs font-semibold">
                <CheckCircle2 className="w-4 h-4" />
                <span>
                  {interview.questions?.length} Personalized Questions Ready ({interview.language})
                </span>
              </div>
              <h2 className="text-xl font-bold text-slate-900 mt-1">
                {interview.job_role} — {interview.interview_type} ({interview.difficulty})
              </h2>
            </div>

            <div className="flex flex-wrap gap-3">
              <button
                type="button"
                disabled={regenerating}
                onClick={() => generateOrLoad(true)}
                className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl border border-slate-300 text-slate-700 hover:bg-slate-50 text-sm font-semibold"
              >
                <RefreshCw className={`w-4 h-4 ${regenerating ? 'animate-spin' : ''}`} />
                <span>Regenerate</span>
              </button>
              <button
                type="button"
                onClick={() => navigate(`/interview/${interviewId}`)}
                className="inline-flex items-center gap-2 px-6 py-2.5 rounded-xl bg-brand-600 hover:bg-brand-700 text-white text-sm font-semibold shadow-sm"
              >
                <Mic className="w-4 h-4" />
                <span>Start Voice Interview</span>
              </button>
            </div>
          </div>

          <div className="space-y-3">
            {(interview.questions || []).map((q, idx) => (
              <div key={q.id} className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm">
                <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
                  <span className="inline-flex items-center gap-1.5 text-xs font-bold text-brand-700 bg-indigo-50 px-2.5 py-1 rounded-full">
                    <Sparkles className="w-3.5 h-3.5" />
                    Question {idx + 1} · {q.category}
                  </span>
                  <span className="text-xs font-medium text-slate-500">Focus: {q.target_skill}</span>
                </div>
                <p className="text-sm sm:text-base font-medium text-slate-900">{q.question_text}</p>
              </div>
            ))}
          </div>
        </div>
      )}
    </SidebarLayout>
  );
}
