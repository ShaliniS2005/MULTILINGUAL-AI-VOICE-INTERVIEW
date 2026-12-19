import { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import {
  ArrowRight,
  Award,
  Briefcase,
  Code2,
  FolderGit2,
  GraduationCap,
  Sparkles,
  AlertTriangle,
  CheckCircle2,
} from 'lucide-react';
import SidebarLayout from '../components/SidebarLayout';
import { useInterviewFlow } from '../context/InterviewContext';
import api from '../api/client';

export default function ResumeAnalysisPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { flow, updateFlow } = useInterviewFlow();

  const [resume, setResume] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    async function loadResume() {
      setLoading(true);
      setError('');
      try {
        let targetId = id || flow.resumeId;
        if (!targetId) {
          const listRes = await api.get('/api/resumes');
          const first = listRes.data.resumes?.[0];
          if (!first) {
            if (active) {
              setResume(null);
              setLoading(false);
            }
            return;
          }
          targetId = first.id;
        }
        const { data } = await api.get(`/api/resumes/${targetId}/analysis`);
        if (active) {
          setResume(data.resume);
          updateFlow({ resumeId: data.resume.id, resumeName: data.resume.file_name });
        }
      } catch (err) {
        if (active) setError(err.response?.data?.detail || 'Could not load resume analysis.');
      } finally {
        if (active) setLoading(false);
      }
    }
    loadResume();
    return () => {
      active = false;
    };
  }, [id]);

  const handleProceed = () => {
    if (!resume) return;
    updateFlow({ resumeId: resume.id, resumeName: resume.file_name });
    navigate('/job-role');
  };

  return (
    <SidebarLayout
      title="AI Resume NLP Analysis"
      subtitle="Detailed extraction of skills, education, projects, experience, and skill gaps"
    >
      {loading ? (
        <div className="bg-white rounded-2xl border border-slate-200 p-12 text-center text-sm text-slate-500">
          Loading NLP resume analysis...
        </div>
      ) : error ? (
        <div className="bg-rose-50 border border-rose-200 rounded-2xl p-6 text-rose-700 text-sm">
          {error}
        </div>
      ) : !resume ? (
        <div className="bg-white rounded-2xl border border-slate-200 p-10 text-center">
          <p className="text-slate-600 text-sm">No resume found yet. Please upload a PDF or DOCX resume first.</p>
          <Link
            to="/resume-upload"
            className="mt-4 inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-brand-600 text-white text-sm font-semibold hover:bg-brand-700"
          >
            Go to Resume Upload
          </Link>
        </div>
      ) : (
        <div className="space-y-6">
          <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
            <div>
              <span className="text-xs font-semibold uppercase tracking-wider text-brand-600">
                Analyzed Resume Report
              </span>
              <h2 className="text-xl font-bold text-slate-900 mt-0.5">
                {resume.candidate_name} — <span className="text-slate-500 font-medium text-base">{resume.file_name}</span>
              </h2>
              <p className="text-sm text-slate-600 mt-2">{resume.analysis?.summary}</p>
            </div>
            <button
              type="button"
              onClick={handleProceed}
              className="shrink-0 inline-flex items-center gap-2 px-5 py-3 rounded-xl bg-brand-600 hover:bg-brand-700 text-white text-sm font-semibold shadow-sm"
            >
              <span>Next: Select Job Role</span>
              <ArrowRight className="w-4 h-4" />
            </button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
              <div className="flex items-center gap-2 mb-3">
                <Code2 className="w-5 h-5 text-brand-600" />
                <h3 className="font-bold text-slate-900">Programming Languages & Technical Skills</h3>
              </div>
              <div className="flex flex-wrap gap-2">
                {(resume.skills || []).length > 0 ? (
                  resume.skills.map((skill) => (
                    <span
                      key={skill}
                      className="px-3 py-1 rounded-full text-xs font-semibold bg-indigo-50 text-brand-700 border border-indigo-100"
                    >
                      {skill}
                    </span>
                  ))
                ) : (
                  <p className="text-sm text-slate-500">No explicit skills detected.</p>
                )}
              </div>
            </div>

            <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
              <div className="flex items-center gap-2 mb-3">
                <GraduationCap className="w-5 h-5 text-brand-600" />
                <h3 className="font-bold text-slate-900">Education & Certifications</h3>
              </div>
              <ul className="space-y-1.5 text-sm text-slate-700">
                {(resume.education || []).map((ed, i) => (
                  <li key={i}>• {ed}</li>
                ))}
                {(resume.certifications || []).map((cert, i) => (
                  <li key={`c-${i}`} className="flex items-center gap-1.5 text-emerald-700">
                    <Award className="w-4 h-4 shrink-0" />
                    <span>{cert}</span>
                  </li>
                ))}
                {!resume.education?.length && !resume.certifications?.length && (
                  <li className="text-slate-400">No education or certification lines extracted.</li>
                )}
              </ul>
            </div>

            <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
              <div className="flex items-center gap-2 mb-3">
                <FolderGit2 className="w-5 h-5 text-brand-600" />
                <h3 className="font-bold text-slate-900">Identified Projects</h3>
              </div>
              <ul className="space-y-2 text-sm text-slate-700">
                {(resume.projects || []).length > 0 ? (
                  resume.projects.map((p, i) => <li key={i}>• {p}</li>)
                ) : (
                  <li className="text-slate-400">No dedicated projects section detected.</li>
                )}
              </ul>
            </div>

            <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
              <div className="flex items-center gap-2 mb-3">
                <Briefcase className="w-5 h-5 text-brand-600" />
                <h3 className="font-bold text-slate-900">Internships & Experience</h3>
              </div>
              <ul className="space-y-2 text-sm text-slate-700">
                {(resume.experience || []).length > 0 ? (
                  resume.experience.map((exp, i) => <li key={i}>• {exp}</li>)
                ) : (
                  <li className="text-slate-400">No internship or work experience section detected.</li>
                )}
              </ul>
            </div>

            <div className="bg-emerald-50/60 rounded-2xl border border-emerald-200 p-6">
              <div className="flex items-center gap-2 mb-3">
                <Sparkles className="w-5 h-5 text-emerald-700" />
                <h3 className="font-bold text-emerald-950">Resume Strengths</h3>
              </div>
              <ul className="space-y-2 text-sm text-emerald-900">
                {(resume.analysis?.strengths || []).map((s, i) => (
                  <li key={i} className="flex items-start gap-2">
                    <CheckCircle2 className="w-4 h-4 shrink-0 mt-0.5 text-emerald-600" />
                    <span>{s}</span>
                  </li>
                ))}
              </ul>
            </div>

            <div className="bg-amber-50/70 rounded-2xl border border-amber-200 p-6">
              <div className="flex items-center gap-2 mb-3">
                <AlertTriangle className="w-5 h-5 text-amber-700" />
                <h3 className="font-bold text-amber-950">Missing / Recommended Skills</h3>
              </div>
              <div className="flex flex-wrap gap-2">
                {(resume.analysis?.missing_skills || []).map((skill) => (
                  <span
                    key={skill}
                    className="px-3 py-1 rounded-full text-xs font-semibold bg-white border border-amber-200 text-amber-900"
                  >
                    {skill}
                  </span>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}
    </SidebarLayout>
  );
}
