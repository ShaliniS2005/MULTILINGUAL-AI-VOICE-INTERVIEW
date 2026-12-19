import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { History, TrendingUp, ArrowRight } from 'lucide-react';
import { Line } from 'react-chartjs-2';
import SidebarLayout from '../components/SidebarLayout';
import api from '../api/client';

export default function InterviewHistoryPage() {
  const [history, setHistory] = useState([]);
  const [summary, setSummary] = useState({});
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const { data } = await api.get('/api/interviews/history');
        if (active) {
          setHistory(data.history || []);
          setSummary(data.summary || {});
        }
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, []);

  const completed = history.filter((h) => h.percentage !== null && h.percentage !== undefined).reverse();

  const chartData = {
    labels: completed.map((item, idx) => `#${idx + 1} (${item.language})`),
    datasets: [
      {
        label: 'Score (%)',
        data: completed.map((item) => item.percentage),
        borderColor: '#4f46e5',
        backgroundColor: 'rgba(79, 70, 229, 0.12)',
        fill: true,
        tension: 0.3,
      },
    ],
  };

  return (
    <SidebarLayout
      title="Interview History & Progress"
      subtitle="Compare past interview scores and inspect full evaluation reports"
    >
      <div className="space-y-6">
        <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
          <div className="flex flex-wrap items-center justify-between gap-4 mb-4">
            <div className="flex items-center gap-2">
              <TrendingUp className="w-5 h-5 text-brand-600" />
              <h2 className="font-bold text-slate-900">Score Comparison Over Time</h2>
            </div>
            <div className="flex gap-4 text-xs font-semibold text-slate-600">
              <span>Completed: {summary.completed_interviews ?? 0}</span>
              <span>Average: {summary.average_percentage ?? 0}%</span>
              <span>Best: {summary.best_percentage ?? 0}%</span>
            </div>
          </div>
          {completed.length > 0 ? (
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
            <p className="text-sm text-slate-400 text-center py-8">No completed interviews to compare yet.</p>
          )}
        </div>

        <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
          <div className="px-6 py-4 border-b border-slate-100 flex items-center gap-2">
            <History className="w-5 h-5 text-brand-600" />
            <h3 className="font-bold text-slate-900">All Interview Sessions</h3>
          </div>

          {loading ? (
            <p className="p-8 text-center text-sm text-slate-500">Loading history...</p>
          ) : history.length === 0 ? (
            <p className="p-8 text-center text-sm text-slate-500">No interview sessions recorded yet.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm text-left">
                <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                  <tr>
                    <th className="px-6 py-3">Date</th>
                    <th className="px-6 py-3">Job Role</th>
                    <th className="px-6 py-3">Language</th>
                    <th className="px-6 py-3">Type</th>
                    <th className="px-6 py-3">Questions</th>
                    <th className="px-6 py-3">Score</th>
                    <th className="px-6 py-3 text-right">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {history.map((item) => (
                    <tr key={item.id} className="hover:bg-slate-50/60">
                      <td className="px-6 py-3.5 text-slate-600">
                        {item.created_at ? new Date(item.created_at).toLocaleDateString() : '—'}
                      </td>
                      <td className="px-6 py-3.5 font-semibold text-slate-900">{item.job_role}</td>
                      <td className="px-6 py-3.5 text-slate-700">{item.language}</td>
                      <td className="px-6 py-3.5 text-slate-600">{item.interview_type}</td>
                      <td className="px-6 py-3.5 text-slate-600">{item.question_count}</td>
                      <td className="px-6 py-3.5">
                        {item.percentage !== null && item.percentage !== undefined ? (
                          <span className="px-2.5 py-1 rounded-full text-xs font-bold bg-indigo-50 text-brand-700">
                            {item.percentage}% ({item.performance_level})
                          </span>
                        ) : (
                          <span className="px-2.5 py-1 rounded-full text-xs font-medium bg-amber-50 text-amber-700 capitalize">
                            {item.status}
                          </span>
                        )}
                      </td>
                      <td className="px-6 py-3.5 text-right">
                        {item.status === 'completed' ? (
                          <Link
                            to={`/results/${item.id}`}
                            className="inline-flex items-center gap-1 text-xs font-semibold text-brand-600 hover:underline"
                          >
                            <span>View Report</span>
                            <ArrowRight className="w-3.5 h-3.5" />
                          </Link>
                        ) : (
                          <Link
                            to={`/interview/${item.id}`}
                            className="inline-flex items-center gap-1 text-xs font-semibold text-amber-600 hover:underline"
                          >
                            <span>Continue</span>
                            <ArrowRight className="w-3.5 h-3.5" />
                          </Link>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </SidebarLayout>
  );
}
