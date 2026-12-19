import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { SlidersHorizontal, Sparkles, AlertCircle } from 'lucide-react';
import SidebarLayout from '../components/SidebarLayout';
import { useInterviewFlow } from '../context/InterviewContext';
import api from '../api/client';

const TYPES = ['Technical', 'HR', 'Behavioral', 'Mixed'];
const DIFFICULTIES = ['Beginner', 'Intermediate', 'Advanced'];
const QUESTION_COUNTS = [5, 10, 15];
const PRESET_ROLES = [
  'Python Developer',
  'Java Developer',
  'Full Stack Developer',
  'Frontend Developer',
  'Backend Developer',
  'AI/ML Engineer',
  'Data Analyst',
  'Data Scientist',
  'Software Engineer',
  'Web Developer',
  'HR Interview',
];
const SUPPORTED_LANGUAGES = ['English', 'Tamil', 'Hindi'];

export default function ConfigureInterviewPage() {
  const navigate = useNavigate();
  const { flow, updateFlow } = useInterviewFlow();

  const [resumes, setResumes] = useState([]);
  const [selectedResumeId, setSelectedResumeId] = useState(flow.resumeId || '');
  const [selectedJobRole, setSelectedJobRole] = useState(flow.jobRole || '');
  const [selectedLanguage, setSelectedLanguage] = useState(flow.language || '');
  const [interviewType, setInterviewType] = useState(flow.interviewType || 'Mixed');
  const [difficulty, setDifficulty] = useState(flow.difficulty || 'Intermediate');
  const [questionCount, setQuestionCount] = useState(flow.questionCount || 5);
  const [durationMinutes, setDurationMinutes] = useState(flow.durationMinutes || 15);
  const [creating, setCreating] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    async function loadResumes() {
      try {
        const { data } = await api.get('/api/resumes');
        if (active) setResumes(data.resumes || []);
      } catch {
        // Keep current flow selection if resume list fails to refresh
      }
    }
    loadResumes();
    return () => {
      active = false;
    };
  }, []);

  if (!flow.resumeId || !flow.jobRole || !flow.language) {
    return (
      <SidebarLayout title="Interview Configuration" subtitle="Step 4 of Interview Setup">
        <div className="bg-amber-50 border border-amber-200 rounded-2xl p-6 max-w-xl">
          <div className="flex items-start gap-3">
            <AlertCircle className="w-5 h-5 text-amber-600 shrink-0 mt-0.5" />
            <div>
              <h3 className="font-bold text-amber-950">Mandatory Setup Steps Incomplete</h3>
              <p className="text-sm text-amber-800 mt-1">
                Please complete Resume Upload, Job Role Selection, and Language Selection before configuring your interview.
              </p>
              <button
                type="button"
                onClick={() =>
                  navigate(
                    !flow.resumeId
                      ? '/resume-upload'
                      : !flow.jobRole
                      ? '/job-role'
                      : '/language'
                  )
                }
                className="mt-4 px-4 py-2 rounded-xl bg-brand-600 text-white text-sm font-semibold hover:bg-brand-700"
              >
                Complete Required Step
              </button>
            </div>
          </div>
        </div>
      </SidebarLayout>
    );
  }

  const activeResume = resumes.find((r) => r.id === selectedResumeId);
  const activeResumeName = activeResume?.file_name || flow.resumeName;

  const handleResumeChange = (nextId) => {
    setSelectedResumeId(nextId);
    const match = resumes.find((r) => r.id === nextId);
    updateFlow({
      resumeId: nextId,
      resumeName: match?.file_name || flow.resumeName,
    });
  };

  const handleRoleChange = (nextRole) => {
    setSelectedJobRole(nextRole);
    updateFlow({ jobRole: nextRole });
  };

  const handleLanguageChange = (nextLang) => {
    setSelectedLanguage(nextLang);
    updateFlow({ language: nextLang });
  };

  const handleQuestionCountChange = (count) => {
    setQuestionCount(count);
    setDurationMinutes(count * 3);
  };

  const handleCreateAndGenerate = async () => {
    setCreating(true);
    setError('');
    try {
      updateFlow({
        resumeId: selectedResumeId,
        resumeName: activeResumeName,
        jobRole: selectedJobRole,
        language: selectedLanguage,
        interviewType,
        difficulty,
        questionCount,
        durationMinutes,
      });

      const { data } = await api.post('/api/interviews/create', {
        resume_id: selectedResumeId,
        job_role: selectedJobRole,
        custom_job_description: flow.customJobDescription || '',
        language: selectedLanguage,
        interview_type: interviewType,
        difficulty,
        question_count: questionCount,
        duration_minutes: Number(durationMinutes),
      });

      const interviewId = data.interview.id;
      updateFlow({ interviewId });
      navigate(`/generate-questions/${interviewId}`);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to create interview configuration.');
    } finally {
      setCreating(false);
    }
  };

  const roleOptions = PRESET_ROLES.includes(selectedJobRole)
    ? PRESET_ROLES
    : [selectedJobRole, ...PRESET_ROLES];

  return (
    <SidebarLayout
      title="Configure Interview"
      subtitle="Step 4 of Interview Setup — Review your selections and customize interview parameters"
    >
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 bg-white rounded-2xl border border-slate-200 p-6 sm:p-8 shadow-sm space-y-6">
          <div className="flex items-center gap-2">
            <SlidersHorizontal className="w-5 h-5 text-brand-600" />
            <h2 className="text-lg font-bold text-slate-900">Interview Parameters</h2>
          </div>

          {error && (
            <div className="p-3.5 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-sm flex items-center gap-2">
              <AlertCircle className="w-4 h-4" />
              <span>{error}</span>
            </div>
          )}

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1.5">Uploaded Resume</label>
              <select
                value={selectedResumeId}
                onChange={(e) => handleResumeChange(e.target.value)}
                className="w-full px-3 py-2.5 rounded-xl border border-slate-300 bg-white text-sm font-medium text-slate-800 focus:ring-2 focus:ring-brand-500 outline-none"
              >
                {resumes.length > 0 ? (
                  resumes.map((r) => (
                    <option key={r.id} value={r.id}>
                      {r.file_name}
                    </option>
                  ))
                ) : (
                  <option value={selectedResumeId}>{activeResumeName || 'Selected Resume'}</option>
                )}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1.5">Job Role</label>
              <select
                value={selectedJobRole}
                onChange={(e) => handleRoleChange(e.target.value)}
                className="w-full px-3 py-2.5 rounded-xl border border-slate-300 bg-white text-sm font-medium text-slate-800 focus:ring-2 focus:ring-brand-500 outline-none"
              >
                {roleOptions.map((role) => (
                  <option key={role} value={role}>
                    {role}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1.5">Preferred Language</label>
              <select
                value={selectedLanguage}
                onChange={(e) => handleLanguageChange(e.target.value)}
                className="w-full px-3 py-2.5 rounded-xl border border-slate-300 bg-white text-sm font-medium text-slate-800 focus:ring-2 focus:ring-brand-500 outline-none"
              >
                {SUPPORTED_LANGUAGES.map((lang) => (
                  <option key={lang} value={lang}>
                    {lang}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div>
            <label className="block text-sm font-semibold text-slate-700 mb-2">Interview Type</label>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
              {TYPES.map((t) => (
                <button
                  key={t}
                  type="button"
                  onClick={() => setInterviewType(t)}
                  className={`py-2.5 px-3 rounded-xl border text-sm font-semibold transition-colors ${
                    interviewType === t
                      ? 'border-brand-600 bg-brand-600 text-white'
                      : 'border-slate-200 text-slate-700 hover:bg-slate-50'
                  }`}
                >
                  {t}
                </button>
              ))}
            </div>
          </div>

          <div>
            <label className="block text-sm font-semibold text-slate-700 mb-2">Difficulty Level</label>
            <div className="grid grid-cols-3 gap-3">
              {DIFFICULTIES.map((d) => (
                <button
                  key={d}
                  type="button"
                  onClick={() => setDifficulty(d)}
                  className={`py-2.5 px-3 rounded-xl border text-sm font-semibold transition-colors ${
                    difficulty === d
                      ? 'border-brand-600 bg-brand-600 text-white'
                      : 'border-slate-200 text-slate-700 hover:bg-slate-50'
                  }`}
                >
                  {d}
                </button>
              ))}
            </div>
          </div>

          <div>
            <label className="block text-sm font-semibold text-slate-700 mb-2">Number of Questions</label>
            <div className="grid grid-cols-3 gap-3">
              {QUESTION_COUNTS.map((count) => (
                <button
                  key={count}
                  type="button"
                  onClick={() => handleQuestionCountChange(count)}
                  className={`py-2.5 px-3 rounded-xl border text-sm font-semibold transition-colors ${
                    questionCount === count
                      ? 'border-brand-600 bg-brand-600 text-white'
                      : 'border-slate-200 text-slate-700 hover:bg-slate-50'
                  }`}
                >
                  {count} Questions
                </button>
              ))}
            </div>
          </div>

          <div>
            <label className="block text-sm font-semibold text-slate-700 mb-2">
              Interview Duration: <span className="text-brand-600">{durationMinutes} minutes</span>
            </label>
            <input
              type="range"
              min={5}
              max={60}
              step={5}
              value={durationMinutes}
              onChange={(e) => setDurationMinutes(Number(e.target.value))}
              className="w-full accent-brand-600"
            />
            <div className="flex justify-between text-xs text-slate-400 mt-1">
              <span>5 min</span>
              <span>30 min</span>
              <span>60 min</span>
            </div>
          </div>
        </div>

        <div className="bg-slate-900 text-white rounded-2xl p-6 shadow-lg flex flex-col justify-between">
          <div>
            <span className="text-xs font-semibold uppercase tracking-wider text-indigo-300">
              Interview Summary
            </span>
            <h3 className="text-xl font-bold mt-1">Ready to Generate Questions</h3>

            <dl className="mt-6 space-y-3.5 text-sm">
              <div className="flex justify-between gap-2 border-b border-slate-800 pb-2">
                <dt className="text-slate-400">Resume</dt>
                <dd className="font-semibold text-right truncate max-w-[180px]">{activeResumeName}</dd>
              </div>
              <div className="flex justify-between gap-2 border-b border-slate-800 pb-2">
                <dt className="text-slate-400">Job Role</dt>
                <dd className="font-semibold text-right">{selectedJobRole}</dd>
              </div>
              <div className="flex justify-between gap-2 border-b border-slate-800 pb-2">
                <dt className="text-slate-400">Language</dt>
                <dd className="font-semibold text-indigo-300">{selectedLanguage}</dd>
              </div>
              <div className="flex justify-between gap-2 border-b border-slate-800 pb-2">
                <dt className="text-slate-400">Type & Difficulty</dt>
                <dd className="font-semibold">{interviewType} · {difficulty}</dd>
              </div>
              <div className="flex justify-between gap-2 border-b border-slate-800 pb-2">
                <dt className="text-slate-400">Questions</dt>
                <dd className="font-semibold">{questionCount}</dd>
              </div>
              <div className="flex justify-between gap-2">
                <dt className="text-slate-400">Duration</dt>
                <dd className="font-semibold">{durationMinutes} minutes</dd>
              </div>
            </dl>
          </div>

          <button
            type="button"
            disabled={creating}
            onClick={handleCreateAndGenerate}
            className="mt-8 w-full flex items-center justify-center gap-2 py-3.5 rounded-xl bg-brand-600 hover:bg-brand-500 disabled:opacity-60 font-semibold text-sm transition-colors shadow-lg shadow-brand-600/30"
          >
            <Sparkles className="w-4 h-4" />
            <span>{creating ? 'Creating Session...' : 'Generate Personalized Questions'}</span>
          </button>
        </div>
      </div>
    </SidebarLayout>
  );
}
