import { Link } from 'react-router-dom';
import { Mic, Languages, FileSearch, BarChart3, ShieldCheck, ArrowRight } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export default function LandingPage() {
  const { isAuthenticated } = useAuth();

  const features = [
    {
      icon: FileSearch,
      title: 'AI Resume NLP Analysis',
      desc: 'Upload PDF or DOCX resumes to extract skills, projects, experience, and identify skill gaps.',
    },
    {
      icon: Languages,
      title: 'True Multilingual Voice',
      desc: 'Conduct interviews natively in English, Tamil, or Hindi with language-specific STT and TTS.',
    },
    {
      icon: Mic,
      title: 'Personalized Questions',
      desc: 'Questions dynamically generated from your uploaded resume, target job role, and language.',
    },
    {
      icon: BarChart3,
      title: 'Rubric-Based Evaluation',
      desc: 'Semantic similarity, keyword coverage, and technical accuracy scored transparently out of 100.',
    },
  ];

  return (
    <div className="min-h-screen bg-gradient-to-b from-slate-950 via-slate-900 to-indigo-950 text-white">
      <header className="max-w-7xl mx-auto px-6 py-5 flex items-center justify-between">
        <div className="flex items-center gap-2.5">
          <div className="w-10 h-10 rounded-xl bg-brand-600 flex items-center justify-center shadow-lg shadow-brand-600/40">
            <Mic className="w-5 h-5 text-white" />
          </div>
          <span className="text-xl font-bold tracking-tight">VoxHire AI</span>
        </div>
        <div className="flex items-center gap-3">
          {isAuthenticated ? (
            <Link
              to="/dashboard"
              className="px-5 py-2.5 rounded-xl bg-brand-600 hover:bg-brand-500 font-semibold text-sm transition-colors"
            >
              Go to Dashboard
            </Link>
          ) : (
            <>
              <Link
                to="/login"
                className="px-4 py-2 rounded-xl text-sm font-medium text-slate-200 hover:text-white hover:bg-white/10 transition-colors"
              >
                Login
              </Link>
              <Link
                to="/register"
                className="px-5 py-2.5 rounded-xl bg-brand-600 hover:bg-brand-500 text-sm font-semibold transition-colors shadow-lg shadow-brand-600/30"
              >
                Get Started
              </Link>
            </>
          )}
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-6 pt-16 pb-24">
        <div className="max-w-3xl">
          <span className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-brand-500/20 border border-brand-400/30 text-brand-200 text-xs font-semibold mb-6">
            <ShieldCheck className="w-4 h-4" />
            English · தமிழ் (Tamil) · हिन्दी (Hindi)
          </span>
          <h1 className="text-4xl sm:text-6xl font-extrabold tracking-tight leading-tight">
            Multilingual AI-Powered{' '}
            <span className="text-transparent bg-clip-text bg-gradient-to-r from-indigo-400 to-cyan-300">
              Voice Interview
            </span>{' '}
            Platform
          </h1>
          <p className="mt-6 text-lg text-slate-300 leading-relaxed">
            Upload your resume, choose your target role and preferred language, and practice real-time voice interviews
            powered by personalized AI question generation, speech recognition, and transparent rubric scoring.
          </p>
          <div className="mt-8 flex flex-wrap gap-4">
            <Link
              to={isAuthenticated ? '/dashboard' : '/register'}
              className="inline-flex items-center gap-2 px-6 py-3.5 rounded-xl bg-brand-600 hover:bg-brand-500 font-semibold text-base transition-colors shadow-xl shadow-brand-600/30"
            >
              <span>{isAuthenticated ? 'Open Dashboard' : 'Create Free Account'}</span>
              <ArrowRight className="w-5 h-5" />
            </Link>
            {!isAuthenticated && (
              <Link
                to="/login"
                className="inline-flex items-center gap-2 px-6 py-3.5 rounded-xl bg-white/10 hover:bg-white/15 border border-white/15 font-semibold text-base transition-colors"
              >
                Sign In
              </Link>
            )}
          </div>
        </div>

        <div className="mt-20 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          {features.map((item) => {
            const Icon = item.icon;
            return (
              <div
                key={item.title}
                className="rounded-2xl bg-white/5 border border-white/10 p-6 backdrop-blur-sm hover:border-brand-400/40 transition-colors"
              >
                <div className="w-11 h-11 rounded-xl bg-brand-500/20 text-indigo-300 flex items-center justify-center mb-4">
                  <Icon className="w-6 h-6" />
                </div>
                <h3 className="text-lg font-semibold text-white">{item.title}</h3>
                <p className="mt-2 text-sm text-slate-300 leading-relaxed">{item.desc}</p>
              </div>
            );
          })}
        </div>
      </main>
    </div>
  );
}
