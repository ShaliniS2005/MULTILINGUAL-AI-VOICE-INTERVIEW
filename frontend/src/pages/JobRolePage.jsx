import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Briefcase, ArrowRight, CheckCircle2, AlertCircle } from 'lucide-react';
import SidebarLayout from '../components/SidebarLayout';
import { useInterviewFlow } from '../context/InterviewContext';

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
  'Custom Job Role',
];

export default function JobRolePage() {
  const navigate = useNavigate();
  const { flow, updateFlow } = useInterviewFlow();

  const isPreset = PRESET_ROLES.includes(flow.jobRole);
  const [selectedRole, setSelectedRole] = useState(
    flow.jobRole ? (isPreset ? flow.jobRole : 'Custom Job Role') : ''
  );
  const [customTitle, setCustomTitle] = useState(!isPreset && flow.jobRole ? flow.jobRole : '');
  const [customDesc, setCustomDesc] = useState(flow.customJobDescription || '');
  const [error, setError] = useState('');

  if (!flow.resumeId) {
    return (
      <SidebarLayout title="Job Role Selection" subtitle="Step 2 of Interview Setup">
        <div className="bg-amber-50 border border-amber-200 rounded-2xl p-6 max-w-xl">
          <div className="flex items-start gap-3">
            <AlertCircle className="w-5 h-5 text-amber-600 shrink-0 mt-0.5" />
            <div>
              <h3 className="font-bold text-amber-950">Resume Required First</h3>
              <p className="text-sm text-amber-800 mt-1">
                Please upload or select a resume before choosing a job role so AI questions can be personalized to your background.
              </p>
              <button
                type="button"
                onClick={() => navigate('/resume-upload')}
                className="mt-4 px-4 py-2 rounded-xl bg-brand-600 text-white text-sm font-semibold hover:bg-brand-700"
              >
                Go to Resume Upload
              </button>
            </div>
          </div>
        </div>
      </SidebarLayout>
    );
  }

  const handleContinue = () => {
    setError('');
    if (!selectedRole) {
      setError('Please select a target job role.');
      return;
    }
    const finalRole = selectedRole === 'Custom Job Role' ? customTitle.trim() : selectedRole;
    if (!finalRole || finalRole.length < 2) {
      setError('Please enter your custom job role title.');
      return;
    }
    updateFlow({
      jobRole: finalRole,
      customJobDescription: customDesc.trim(),
    });
    navigate('/language');
  };

  return (
    <SidebarLayout
      title="Select Target Job Role"
      subtitle={`Step 2 of Interview Setup · Active Resume: ${flow.resumeName || 'Selected'}`}
    >
      <div className="space-y-6">
        {error && (
          <div className="p-3.5 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-sm flex items-center gap-2">
            <AlertCircle className="w-4 h-4" />
            <span>{error}</span>
          </div>
        )}

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {PRESET_ROLES.map((role) => {
            const active = selectedRole === role;
            return (
              <button
                key={role}
                type="button"
                onClick={() => setSelectedRole(role)}
                className={`text-left p-5 rounded-2xl border-2 transition-all flex items-center justify-between ${
                  active
                    ? 'border-brand-600 bg-brand-50 shadow-sm'
                    : 'border-slate-200 bg-white hover:border-slate-300'
                }`}
              >
                <div className="flex items-center gap-3">
                  <div
                    className={`w-10 h-10 rounded-xl flex items-center justify-center ${
                      active ? 'bg-brand-600 text-white' : 'bg-slate-100 text-slate-600'
                    }`}
                  >
                    <Briefcase className="w-5 h-5" />
                  </div>
                  <span className="font-semibold text-sm text-slate-900">{role}</span>
                </div>
                {active && <CheckCircle2 className="w-5 h-5 text-brand-600 shrink-0" />}
              </button>
            );
          })}
        </div>

        <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
          {selectedRole === 'Custom Job Role' && (
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">Custom Job Role Title *</label>
              <input
                type="text"
                value={customTitle}
                onChange={(e) => setCustomTitle(e.target.value)}
                placeholder="e.g., Cloud DevOps Engineer, Embedded Systems Engineer"
                className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 focus:ring-2 focus:ring-brand-500 outline-none text-sm"
              />
            </div>
          )}

          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">
              Optional Job Description / Focus Areas
            </label>
            <textarea
              rows={3}
              value={customDesc}
              onChange={(e) => setCustomDesc(e.target.value)}
              placeholder="Paste a job description or specific technologies you want the AI interviewer to emphasize..."
              className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 focus:ring-2 focus:ring-brand-500 outline-none text-sm"
            />
          </div>

          <div className="flex justify-end">
            <button
              type="button"
              onClick={handleContinue}
              className="inline-flex items-center gap-2 px-6 py-3 rounded-xl bg-brand-600 hover:bg-brand-700 text-white font-semibold text-sm shadow-sm"
            >
              <span>Next: Select Language</span>
              <ArrowRight className="w-4 h-4" />
            </button>
          </div>
        </div>
      </div>
    </SidebarLayout>
  );
}
