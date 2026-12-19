import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Award,
  BarChart2,
  CheckCircle2,
  FileUp,
  History,
  Mic,
  TrendingUp,
  ArrowRight,
  FileText,
} from 'lucide-react';
import { Line } from 'react-chartjs-2';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Tooltip,
  Filler,
} from 'chart.js';
import SidebarLayout from '../components/SidebarLayout';
import { useAuth } from '../context/AuthContext';
import api from '../api/client';

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, Tooltip, Filler);

export default function DashboardPage() {
  const { user } = useAuth();
  const [historyData, setHistoryData] = useState({ summary: {}, history: [] });
  const [resumes, setResumes] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const [histRes, resRes] = await Promise.all([
          api.get('/api/interviews/history'),
          api.get('/api/resumes'),
        ]);
        if (active) {
          setHistoryData(histRes.data);
          setResumes(resRes.data.resumes || []);
        }
      } catch {
        // Ignore transient load error
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, []);

  const summary = historyData.summary || {};
  const recent = (historyData.history || []).slice(0, 5);
  const completedForChart = (historyData.history || [])
    .filter((h) => h.percentage !== null && h.percentage !== undefined)
    .slice(0, 8)
    .reverse();

  const chartData = {
    labels: completedForChart.map((item, i) => `#${i + 1} ${item.job_role.slice(0, 12)}`),
    datasets: [
      {
        label: 'Score (%)',
        data: completedForChart.map((item) => item.percentage),
        borderColor: '#4f46e5',
        backgroundColor: 'rgba(79, 70, 229, 0.12)',
        fill: true,
        tension: 0.35,
        pointRadius: 4,
      },
    ],
  };

  return (
    <SidebarLayout
      title={`Welcome back, ${user?.name || 'Candidate'}!`}
      subtitle="Track your interview readiness, uploaded resumes, and multilingual practice scores"
    >
      <div className="bg-gradient-to-r from-brand-700 via-brand-600 to-indigo-600 rounded-2xl p-6 sm:p-8 text-white shadow-lg flex flex-col md:flex-row items-start md:items-center justify-between gap-6">
        <div>
          <span className="inline-block px-3 py-1 rounded-full bg-white/15 text-xs font-semibold mb-3">
            Personalized AI Voice Practice
          </span>
          <h2 className="text-2xl font-bold">Ready for your next multilingual interview?</h2>
          <p className="mt-1.5 text-sm text-indigo-100 max-w-xl">
            Upload your resume, choose your target job role and preferred language (English, Tamil, or Hindi),
            and practice with real-time voice recognition and AI scoring.
          </p>
        </div>
        <div className="flex flex-wrap gap-3 shrink-0">
          <Link
            to="/resume-upload"
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-white/15 hover:bg-white/25 border border-white/25 text-sm font-semibold transition-colors"
          >
            <FileUp className="w-4 h-4" />
            <span>Upload Resume</span>
          </Link>
          <Link
            to={resumes.length > 0 ? '/job-role' : '/resume-upload'}
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-white text-brand-700 hover:bg-indigo-50 text-sm font-bold transition-colors shadow"
          >
            <Mic className="w-4 h-4" />
            <span>Start New Interview</span>
          </Link>
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5 mt-6">
        <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-sm font-medium text-slate-500">Total Interviews</span>
            <CheckCircle2 className="w-5 h-5 text-brand-600" />
          </div>
          <p className="mt-3 text-3xl font-bold text-slate-900">
            {loading ? '—' : summary.completed_interviews ?? 0}
          </p>
          <p className="mt-1 text-xs text-slate-500">{summary.total_interviews ?? 0} sessions created</p>
        </div>

        <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-sm font-medium text-slate-500">Average Score</span>
            <TrendingUp className="w-5 h-5 text-emerald-600" />
          </div>
          <p className="mt-3 text-3xl font-bold text-slate-900">
            {loading ? '—' : `${summary.average_percentage ?? 0}%`}
          </p>
          <p className="mt-1 text-xs text-slate-500">Across completed interviews</p>
        </div>

        <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-sm font-medium text-slate-500">Best Score</span>
            <Award className="w-5 h-5 text-amber-500" />
          </div>
          <p className="mt-3 text-3xl font-bold text-slate-900">
            {loading ? '—' : `${summary.best_percentage ?? 0}%`}
          </p>
          <p className="mt-1 text-xs text-slate-500">Personal highest percentage</p>
        </div>

        <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-sm font-medium text-slate-500">Uploaded Resumes</span>
            <FileText className="w-5 h-5 text-indigo-600" />
          </div>
          <p className="mt-3 text-3xl font-bold text-slate-900">{loading ? '—' : resumes.length}</p>
          <Link to="/resume-analysis" className="mt-1 inline-flex items-center gap-1 text-xs font-semibold text-brand-600 hover:underline">
            <span>View NLP analysis</span>
            <ArrowRight className="w-3 h-3" />
          </Link>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mt-6">
        <div className="lg:col-span-2 bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-2">
              <History className="w-5 h-5 text-brand-600" />
              <h3 className="font-bold text-slate-900">Recent Interview History</h3>
            </div>
            <Link to="/history" className="text-xs font-semibold text-brand-600 hover:underline">
              View All
            </Link>
          </div>

          {loading ? (
            <p className="text-sm text-slate-500 py-8 text-center">Loading interview history...</p>
          ) : recent.length === 0 ? (
            <div className="text-center py-10">
              <p className="text-sm text-slate-600">You have not attended any interviews yet.</p>
              <Link
                to="/resume-upload"
                className="mt-3 inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-brand-600 text-white text-sm font-semibold hover:bg-brand-700"
              >
                Upload Resume to Begin
              </Link>
            </div>
          ) : (
            <div className="divide-y divide-slate-100">
              {recent.map((item) => (
                <div key={item.id} className="py-3.5 flex items-center justify-between gap-4">
                  <div>
                    <p className="font-semibold text-sm text-slate-900">{item.job_role}</p>
                    <p className="text-xs text-slate-500">
                      {item.language} · {item.interview_type} · {item.question_count} Qs
                    </p>
                  </div>
                  <div className="flex items-center gap-3">
                    {item.percentage !== null && item.percentage !== undefined ? (
                      <>
                        <span className="px-2.5 py-1 rounded-full text-xs font-bold bg-indigo-50 text-brand-700">
                          {item.percentage}%
                        </span>
                        <Link
                          to={`/results/${item.id}`}
                          className="text-xs font-semibold text-brand-600 hover:underline"
                        >
                          View Report
                        </Link>
                      </>
                    ) : (
                      <Link
                        to={`/interview/${item.id}`}
                        className="text-xs font-semibold text-amber-600 hover:underline"
                      >
                        Resume Session
                      </Link>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
          <div className="flex items-center gap-2 mb-4">
            <BarChart2 className="w-5 h-5 text-brand-600" />
            <h3 className="font-bold text-slate-900">Performance Trend</h3>
          </div>
          {completedForChart.length > 0 ? (
            <div className="h-56">
              <Line
                data={chartData}
                options={{
                  responsive: true,
                  maintainAspectRatio: false,
                  scales: { y: { min: 0, max: 100 } },
                  plugins: { legend: { display: false } },
                }}
              />
            </div>
          ) : (
            <div className="h-56 flex items-center justify-center text-center text-sm text-slate-400">
              Complete an interview to visualize your score progression.
            </div>
          )}
        </div>
      </div>
    </SidebarLayout>
  );
}
