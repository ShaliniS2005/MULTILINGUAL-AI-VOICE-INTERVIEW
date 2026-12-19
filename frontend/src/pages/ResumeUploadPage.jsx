import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { FileUp, FileText, Trash2, ArrowRight, AlertCircle, CheckCircle2 } from 'lucide-react';
import SidebarLayout from '../components/SidebarLayout';
import { useInterviewFlow } from '../context/InterviewContext';
import api from '../api/client';

export default function ResumeUploadPage() {
  const navigate = useNavigate();
  const { flow, updateFlow } = useInterviewFlow();

  const [file, setFile] = useState(null);
  const [resumes, setResumes] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [loadingList, setLoadingList] = useState(true);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const fetchResumes = async () => {
    try {
      const { data } = await api.get('/api/resumes');
      setResumes(data.resumes || []);
    } catch {
      setError('Could not load saved resumes.');
    } finally {
      setLoadingList(false);
    }
  };

  useEffect(() => {
    fetchResumes();
  }, []);

  const handleFileChange = (e) => {
    setError('');
    setSuccess('');
    const selected = e.target.files?.[0];
    if (!selected) return;
    const ext = selected.name.split('.').pop()?.toLowerCase();
    if (!['pdf', 'docx'].includes(ext)) {
      setError('Only PDF (.pdf) and Word (.docx) files are allowed.');
      setFile(null);
      return;
    }
    if (selected.size > 5 * 1024 * 1024) {
      setError('Resume size must be 5 MB or smaller.');
      setFile(null);
      return;
    }
    setFile(selected);
  };

  const handleUpload = async (e) => {
    e.preventDefault();
    if (!file) {
      setError('Please choose a PDF or DOCX resume file first.');
      return;
    }
    setUploading(true);
    setError('');
    setSuccess('');
    try {
      const formData = new FormData();
      formData.append('file', file);
      const { data } = await api.post('/api/resumes/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      const uploaded = data.resume;
      updateFlow({ resumeId: uploaded.id, resumeName: uploaded.file_name });
      setSuccess('Resume uploaded and analyzed! Redirecting to analysis...');
      await fetchResumes();
      setTimeout(() => navigate(`/resume-analysis/${uploaded.id}`), 800);
    } catch (err) {
      setError(err.response?.data?.detail || 'Resume upload failed.');
    } finally {
      setUploading(false);
    }
  };

  const handleSelectExisting = (resume) => {
    updateFlow({ resumeId: resume.id, resumeName: resume.file_name });
    navigate(`/resume-analysis/${resume.id}`);
  };

  const handleDelete = async (id) => {
    try {
      await api.delete(`/api/resumes/${id}`);
      if (flow.resumeId === id) {
        updateFlow({ resumeId: '', resumeName: '' });
      }
      setResumes((prev) => prev.filter((r) => r.id !== id));
    } catch {
      setError('Could not delete resume.');
    }
  };

  return (
    <SidebarLayout
      title="Resume Upload & Extraction"
      subtitle="Step 1 of Interview Setup — Upload your PDF or DOCX resume for AI skill extraction"
    >
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-2xl border border-slate-200 p-6 sm:p-8 shadow-sm">
          <h2 className="text-lg font-bold text-slate-900">Upload New Resume</h2>
          <p className="text-sm text-slate-500 mt-1">
            Supported formats: <strong>PDF</strong> and <strong>DOCX</strong> (max 5 MB).
          </p>

          {error && (
            <div className="mt-4 flex items-start gap-2.5 p-3.5 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-sm">
              <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
              <span>{error}</span>
            </div>
          )}

          {success && (
            <div className="mt-4 flex items-start gap-2.5 p-3.5 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 text-sm">
              <CheckCircle2 className="w-4 h-4 shrink-0 mt-0.5" />
              <span>{success}</span>
            </div>
          )}

          <form onSubmit={handleUpload} className="mt-6 space-y-5">
            <label className="flex flex-col items-center justify-center border-2 border-dashed border-slate-300 hover:border-brand-500 rounded-2xl p-8 cursor-pointer bg-slate-50/70 transition-colors">
              <FileUp className="w-10 h-10 text-brand-600 mb-3" />
              <span className="text-sm font-semibold text-slate-700">
                {file ? file.name : 'Click to choose your PDF or DOCX resume'}
              </span>
              <span className="text-xs text-slate-400 mt-1">
                {file ? `${(file.size / 1024).toFixed(1)} KB selected` : 'AI will extract skills, projects, and experience'}
              </span>
              <input type="file" accept=".pdf,.docx" onChange={handleFileChange} className="hidden" />
            </label>

            <button
              type="submit"
              disabled={uploading || !file}
              className="w-full flex items-center justify-center gap-2 py-3 rounded-xl bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white font-semibold text-sm transition-colors"
            >
              <FileUp className="w-4 h-4" />
              <span>{uploading ? 'Analyzing Resume with NLP...' : 'Upload & Analyze Resume'}</span>
            </button>
          </form>
        </div>

        <div className="bg-white rounded-2xl border border-slate-200 p-6 sm:p-8 shadow-sm">
          <h2 className="text-lg font-bold text-slate-900">Your Saved Resumes</h2>
          <p className="text-sm text-slate-500 mt-1">Select a previously analyzed resume or review its NLP report.</p>

          {loadingList ? (
            <p className="text-sm text-slate-500 py-8 text-center">Loading saved resumes...</p>
          ) : resumes.length === 0 ? (
            <p className="text-sm text-slate-400 py-10 text-center">No resumes uploaded yet.</p>
          ) : (
            <div className="mt-5 space-y-3">
              {resumes.map((r) => {
                const isSelected = flow.resumeId === r.id;
                return (
                  <div
                    key={r.id}
                    className={`p-4 rounded-xl border transition-colors flex items-center justify-between gap-3 ${
                      isSelected ? 'border-brand-600 bg-brand-50/50' : 'border-slate-200 hover:border-slate-300'
                    }`}
                  >
                    <div className="flex items-start gap-3 min-w-0">
                      <FileText className="w-5 h-5 text-brand-600 shrink-0 mt-0.5" />
                      <div className="min-w-0">
                        <p className="font-semibold text-sm text-slate-900 truncate">{r.file_name}</p>
                        <p className="text-xs text-slate-500 truncate">
                          {r.skills?.slice(0, 4).join(', ') || 'Analyzed'}
                        </p>
                      </div>
                    </div>
                    <div className="flex items-center gap-2 shrink-0">
                      <button
                        type="button"
                        onClick={() => handleSelectExisting(r)}
                        className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-brand-600 text-white text-xs font-semibold hover:bg-brand-700"
                      >
                        <span>Analyze / Use</span>
                        <ArrowRight className="w-3.5 h-3.5" />
                      </button>
                      <button
                        type="button"
                        onClick={() => handleDelete(r.id)}
                        className="p-1.5 rounded-lg text-slate-400 hover:text-rose-600 hover:bg-rose-50"
                        title="Delete resume"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </div>
    </SidebarLayout>
  );
}
