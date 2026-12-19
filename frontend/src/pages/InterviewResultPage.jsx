import { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import {
  Award,
  Download,
  RotateCcw,
  LayoutDashboard,
  CheckCircle2,
  AlertTriangle,
  BookOpen,
  ChevronDown,
  ChevronUp,
} from 'lucide-react';
import { Bar } from 'react-chartjs-2';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  BarElement,
  Tooltip,
  Legend,
} from 'chart.js';
import SidebarLayout from '../components/SidebarLayout';
import api, { resolveApiUrl } from '../api/client';

ChartJS.register(CategoryScale, LinearScale, BarElement, Tooltip, Legend);

export default function InterviewResultPage() {
  const { interviewId } = useParams();
  const navigate = useNavigate();

  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(true);
  const [downloading, setDownloading] = useState(false);
  const [showAnswers, setShowAnswers] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const { data } = await api.get(`/api/results/${interviewId}`);
        if (active) setResult(data.result);
      } catch (err) {
        if (active) setError(err.response?.data?.detail || 'Could not load interview report.');
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, [interviewId]);

  const handleDownloadPdf = async () => {
    setDownloading(true);
    try {
      const response = await api.get(`/api/results/${interviewId}/pdf`, {
        responseType: 'blob',
      });
      const url = URL.createObjectURL(response.data);
      const link = document.createElement('a');
      link.href = url;
      link.download = `interview_report_${interviewId}.pdf`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    } catch {
      setError('Failed to download PDF report.');
    } finally {
      setDownloading(false);
    }
  };

  if (loading) {
    return (
      <SidebarLayout title="Interview Evaluation Report" subtitle="Calculating your performance metrics...">
        <div className="bg-white rounded-2xl border border-slate-200 p-12 text-center text-sm text-slate-500">
          Loading evaluation report...
        </div>
      </SidebarLayout>
    );
  }

  if (error || !result) {
    return (
      <SidebarLayout title="Interview Evaluation Report" subtitle="Unavailable">
        <div className="bg-rose-50 border border-rose-200 rounded-2xl p-6 text-rose-700 text-sm">
          {error || 'Report not found.'}
        </div>
      </SidebarLayout>
    );
  }

  const chartData = {
    labels: (result.questions || []).map((_, idx) => `Q${idx + 1}`),
    datasets: [
      {
        label: 'Score (/100)',
        data: (result.questions || []).map((q) => q.score),
        backgroundColor: (result.questions || []).map((q) =>
          q.score >= 75 ? '#10b981' : q.score >= 50 ? '#4f46e5' : '#f59e0b'
        ),
        borderRadius: 8,
      },
    ],
  };

  return (
    <SidebarLayout
      title="Final Interview Evaluation Report"
      subtitle={`${result.job_role} · ${result.language} · ${result.question_count} Questions`}
    >
      <div className="space-y-6">
        {/* Top Score Summary Card */}
        <div className="bg-gradient-to-r from-slate-900 via-indigo-950 to-brand-900 text-white rounded-2xl p-6 sm:p-8 shadow-lg flex flex-col lg:flex-row items-start lg:items-center justify-between gap-6">
          <div className="space-y-2">
            <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-white/15 text-xs font-semibold">
              <Award className="w-4 h-4 text-amber-300" />
              Performance Level: {result.performance_level}
            </span>
            <h2 className="text-2xl sm:text-3xl font-bold">{result.candidate_name}</h2>
            <p className="text-sm text-indigo-200">
              {result.job_role} · {result.language} · {result.interview_type} ({result.difficulty}) ·{' '}
              {result.interview_date ? new Date(result.interview_date).toLocaleDateString() : ''}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-6">
            <div className="text-center px-6 py-4 rounded-2xl bg-white/10 border border-white/15">
              <p className="text-xs uppercase tracking-wider text-indigo-200">Overall Score</p>
              <p className="text-4xl font-extrabold text-white mt-1">{result.percentage}%</p>
              <p className="text-xs text-indigo-200 mt-0.5">
                {result.total_score} / {result.maximum_score} marks
              </p>
            </div>

            <div className="flex flex-col gap-2.5">
              <button
                type="button"
                disabled={downloading}
                onClick={handleDownloadPdf}
                className="inline-flex items-center justify-center gap-2 px-5 py-2.5 rounded-xl bg-white text-slate-900 hover:bg-indigo-50 text-sm font-bold shadow"
              >
                <Download className="w-4 h-4" />
                <span>{downloading ? 'Generating PDF...' : 'Download PDF Report'}</span>
              </button>
              <div className="flex gap-2">
                <button
                  type="button"
                  onClick={() => navigate('/configure-interview')}
                  className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-white/15 hover:bg-white/25 text-xs font-semibold"
                >
                  <RotateCcw className="w-3.5 h-3.5" />
                  <span>Retake</span>
                </button>
                <Link
                  to="/dashboard"
                  className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-white/15 hover:bg-white/25 text-xs font-semibold"
                >
                  <LayoutDashboard className="w-3.5 h-3.5" />
                  <span>Dashboard</span>
                </Link>
              </div>
            </div>
          </div>
        </div>

        {/* Chart + Strengths/Weaknesses */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
            <h3 className="font-bold text-slate-900 mb-4">Question-by-Question Score Breakdown</h3>
            <div className="h-64">
              <Bar
                data={chartData}
                options={{
                  responsive: true,
                  maintainAspectRatio: false,
                  scales: { y: { min: 0, max: 100 } },
                  plugins: { legend: { display: false } },
                }}
              />
            </div>
          </div>

          <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
            <div className="flex items-center gap-2">
              <BookOpen className="w-5 h-5 text-brand-600" />
              <h3 className="font-bold text-slate-900">Recommended Learning Topics</h3>
            </div>
            <div className="flex flex-wrap gap-2">
              {(result.recommended_topics || []).map((topic) => (
                <span
                  key={topic}
                  className="px-3 py-1 rounded-full text-xs font-semibold bg-indigo-50 text-brand-700 border border-indigo-100"
                >
                  {topic}
                </span>
              ))}
            </div>
            <div className="pt-3 border-t border-slate-100">
              <h4 className="text-sm font-bold text-slate-900 mb-2">Improvement Suggestions</h4>
              <ul className="space-y-1.5 text-xs text-slate-600">
                {(result.suggestions || []).map((s, i) => (
                  <li key={i}>• {s}</li>
                ))}
              </ul>
            </div>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="bg-emerald-50/70 rounded-2xl border border-emerald-200 p-6">
            <div className="flex items-center gap-2 mb-3">
              <CheckCircle2 className="w-5 h-5 text-emerald-700" />
              <h3 className="font-bold text-emerald-950">Strengths</h3>
            </div>
            <ul className="space-y-2 text-sm text-emerald-900">
              {(result.strengths || []).map((s, i) => (
                <li key={i}>• {s}</li>
              ))}
            </ul>
          </div>

          <div className="bg-amber-50/70 rounded-2xl border border-amber-200 p-6">
            <div className="flex items-center gap-2 mb-3">
              <AlertTriangle className="w-5 h-5 text-amber-700" />
              <h3 className="font-bold text-amber-950">Areas to Improve</h3>
            </div>
            <ul className="space-y-2 text-sm text-amber-900">
              {(result.weaknesses || []).map((w, i) => (
                <li key={i}>• {w}</li>
              ))}
            </ul>
          </div>
        </div>

        {/* Detailed Question & Answer Breakdown */}
        <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
          <button
            type="button"
            onClick={() => setShowAnswers((v) => !v)}
            className="w-full flex items-center justify-between text-left"
          >
            <h3 className="text-lg font-bold text-slate-900">Detailed Questions, Answers & Rubric</h3>
            {showAnswers ? <ChevronUp className="w-5 h-5 text-slate-500" /> : <ChevronDown className="w-5 h-5 text-slate-500" />}
          </button>

          {showAnswers && (
            <div className="mt-5 space-y-4">
              {(result.questions || []).map((q, idx) => (
                <div key={q.question_id} className="rounded-xl border border-slate-200 p-5 space-y-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="text-xs font-bold text-brand-700 bg-indigo-50 px-2.5 py-1 rounded-full">
                      Question {idx + 1} · {q.category} · {q.target_skill}
                    </span>
                    <span className="text-sm font-bold text-slate-900">Score: {q.score}/100</span>
                  </div>
                  <p className="font-semibold text-slate-900 text-sm sm:text-base">{q.question_text}</p>
                  <div className="bg-slate-50 rounded-xl p-3.5 text-sm text-slate-700">
                    <p className="text-xs font-semibold text-slate-500 mb-1">Your Answer:</p>
                    <p>{q.answer_text || <em className="text-slate-400">No answer submitted</em>}</p>
                    {q.audio_reference && (
                      <audio controls src={resolveApiUrl(q.audio_reference)} className="w-full h-8 mt-2" />
                    )}
                  </div>
                  {q.evaluation?.feedback && (
                    <p className="text-xs text-slate-600">
                      <strong>AI Evaluation Feedback:</strong> {q.evaluation.feedback}
                    </p>
                  )}
                  {q.evaluation?.rubric && (
                    <div className="flex flex-wrap gap-2 text-[11px] text-slate-600">
                      <span>Relevance: {q.evaluation.rubric.relevance}/20</span>
                      <span>· Technical/Semantic: {q.evaluation.rubric.technical_correctness}/30</span>
                      <span>· Keywords: {q.evaluation.rubric.keyword_coverage}/20</span>
                      <span>· Completeness: {q.evaluation.rubric.completeness}/15</span>
                      <span>· Clarity: {q.evaluation.rubric.clarity}/15</span>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </SidebarLayout>
  );
}
