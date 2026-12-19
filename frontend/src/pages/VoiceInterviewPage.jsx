import { useEffect, useRef, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import {
  Mic,
  Square,
  Volume2,
  RotateCcw,
  Send,
  Clock,
  AlertCircle,
  CheckCircle2,
  Flag,
  Keyboard,
  Loader2,
} from 'lucide-react';
import SidebarLayout from '../components/SidebarLayout';
import api from '../api/client';
import { encodeBlobToWav, getSpeechLocale, speakWithBrowserTTS } from '../utils/audioRecorder';

export default function VoiceInterviewPage() {
  const { interviewId } = useParams();
  const navigate = useNavigate();

  const [interview, setInterview] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [started, setStarted] = useState(false);

  const [currentIndex, setCurrentIndex] = useState(0);
  const [secondsLeft, setSecondsLeft] = useState(900);

  const [isSpeakingAI, setIsSpeakingAI] = useState(false);
  const [isRecording, setIsRecording] = useState(false);
  const [isTranscribing, setIsTranscribing] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isCompleting, setIsCompleting] = useState(false);

  const [micDenied, setMicDenied] = useState(false);
  const [showTextFallback, setShowTextFallback] = useState(false);
  const [audioLevel, setAudioLevel] = useState(0);
  const [recordedAudioUrl, setRecordedAudioUrl] = useState('');
  const [audioRef, setAudioRef] = useState('');

  const [transcript, setTranscript] = useState('');
  const [livePreview, setLivePreview] = useState('');
  const [sttWarning, setSttWarning] = useState('');
  const [lastEvaluation, setLastEvaluation] = useState(null);

  const mediaRecorderRef = useRef(null);
  const mediaStreamRef = useRef(null);
  const audioChunksRef = useRef([]);
  const recognitionRef = useRef(null);
  const liveTranscriptRef = useRef('');
  const analyserRafRef = useRef(null);
  const audioCtxRef = useRef(null);
  const aiAudioRef = useRef(null);
  const questionStartTimeRef = useRef(Date.now());

  // Load interview & restore progress if user refreshed mid-interview
  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const { data } = await api.get(`/api/interviews/${interviewId}`);
        if (!active) return;
        const iv = data.interview;
        if (iv.status === 'completed') {
          navigate(`/results/${interviewId}`, { replace: true });
          return;
        }
        if (!iv.questions || iv.questions.length === 0) {
          navigate(`/generate-questions/${interviewId}`, { replace: true });
          return;
        }
        setInterview(iv);
        const savedAnswers = iv.answers || [];
        const resumeIdx = Math.min(iv.questions.length - 1, iv.current_question_index || 0);
        setCurrentIndex(resumeIdx);
        setSecondsLeft((iv.duration_minutes || 15) * 60);
        if (savedAnswers.length > 0) {
          setStarted(true);
        }
      } catch (err) {
        if (active) setError(err.response?.data?.detail || 'Could not load interview session.');
      } finally {
        if (active) setLoading(false);
      }
    }
    load();

    return () => {
      active = false;
      cleanupAudio();
    };
  }, [interviewId, navigate]);

  const cleanupAudio = () => {
    if (analyserRafRef.current) cancelAnimationFrame(analyserRafRef.current);
    if (recognitionRef.current) {
      try {
        recognitionRef.current.stop();
      } catch {}
    }
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
      try {
        mediaRecorderRef.current.stop();
      } catch {}
    }
    if (mediaStreamRef.current) {
      mediaStreamRef.current.getTracks().forEach((t) => t.stop());
    }
    if (audioCtxRef.current) {
      audioCtxRef.current.close().catch(() => {});
    }
    if (aiAudioRef.current) {
      aiAudioRef.current.pause();
    }
    if ('speechSynthesis' in window) {
      window.speechSynthesis.cancel();
    }
  };

  // Countdown timer once interview starts
  useEffect(() => {
    if (!started || !interview || isCompleting) return;
    const timer = setInterval(() => {
      setSecondsLeft((prev) => {
        if (prev <= 1) {
          clearInterval(timer);
          handleCompleteInterview();
          return 0;
        }
        return prev - 1;
      });
    }, 1000);
    return () => clearInterval(timer);
  }, [started, interview, isCompleting]);

  const speakText = async (text) => {
    if (!text || !interview) return;
    setIsSpeakingAI(true);
    try {
      const response = await api.post(
        '/api/speech/tts',
        { text, language: interview.language },
        { responseType: 'blob' }
      );
      const url = URL.createObjectURL(response.data);
      await new Promise((resolve) => {
        const audio = new Audio(url);
        aiAudioRef.current = audio;
        audio.onended = () => {
          URL.revokeObjectURL(url);
          resolve();
        };
        audio.onerror = () => {
          URL.revokeObjectURL(url);
          resolve();
        };
        audio.play().catch(async () => {
          await speakWithBrowserTTS(text, interview.language);
          resolve();
        });
      });
    } catch {
      await speakWithBrowserTTS(text, interview.language);
    } finally {
      setIsSpeakingAI(false);
    }
  };

  const handleStartInterview = async () => {
    setStarted(true);
    questionStartTimeRef.current = Date.now();
    if (interview.greeting_text) {
      await speakText(interview.greeting_text);
    }
    const q = interview.questions[currentIndex];
    if (q) {
      await speakText(q.question_text);
    }
  };

  const startRecording = async () => {
    setError('');
    setSttWarning('');
    setRecordedAudioUrl('');
    setAudioRef('');
    setLivePreview('');
    liveTranscriptRef.current = '';

    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      setMicDenied(true);
      setShowTextFallback(true);
      setError('Microphone API is unavailable in this browser. Please type your answer below.');
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      mediaStreamRef.current = stream;
      setMicDenied(false);

      // Audio level visualizer
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      const audioCtx = new AudioCtx();
      audioCtxRef.current = audioCtx;
      const source = audioCtx.createMediaStreamSource(stream);
      const analyser = audioCtx.createAnalyser();
      analyser.fftSize = 256;
      source.connect(analyser);
      const dataArray = new Uint8Array(analyser.frequencyBinCount);

      const updateLevel = () => {
        analyser.getByteFrequencyData(dataArray);
        const avg = dataArray.reduce((a, b) => a + b, 0) / dataArray.length;
        setAudioLevel(Math.min(100, Math.round((avg / 128) * 100)));
        analyserRafRef.current = requestAnimationFrame(updateLevel);
      };
      updateLevel();

      // Web Speech API live captioning in selected language (en-IN / ta-IN / hi-IN)
      const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
      if (SpeechRec) {
        const rec = new SpeechRec();
        rec.lang = getSpeechLocale(interview.language);
        rec.continuous = true;
        rec.interimResults = true;
        rec.onresult = (event) => {
          let finalStr = '';
          let interimStr = '';
          for (let i = 0; i < event.results.length; i += 1) {
            const chunk = event.results[i][0].transcript;
            if (event.results[i].isFinal) finalStr += `${chunk} `;
            else interimStr += chunk;
          }
          const combined = `${finalStr}${interimStr}`.trim();
          liveTranscriptRef.current = combined;
          setLivePreview(combined);
        };
        rec.onerror = () => {};
        try {
          rec.start();
          recognitionRef.current = rec;
        } catch {}
      }

      const recorder = new MediaRecorder(stream);
      audioChunksRef.current = [];
      recorder.ondataavailable = (e) => {
        if (e.data.size > 0) audioChunksRef.current.push(e.data);
      };
      recorder.onstop = async () => {
        if (analyserRafRef.current) cancelAnimationFrame(analyserRafRef.current);
        setAudioLevel(0);
        stream.getTracks().forEach((t) => t.stop());
        if (audioCtxRef.current) {
          audioCtxRef.current.close().catch(() => {});
        }
        if (recognitionRef.current) {
          try {
            recognitionRef.current.stop();
          } catch {}
        }

        const rawBlob = new Blob(audioChunksRef.current, { type: recorder.mimeType || 'audio/webm' });
        await processRecordedAudio(rawBlob);
      };

      mediaRecorderRef.current = recorder;
      recorder.start(250);
      setIsRecording(true);
    } catch {
      setMicDenied(true);
      setShowTextFallback(true);
      setError('Microphone permission was denied or no microphone was found. You can still type your answer using the text fallback below.');
    }
  };

  const stopRecording = () => {
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
      mediaRecorderRef.current.stop();
    }
    setIsRecording(false);
  };

  const processRecordedAudio = async (rawBlob) => {
    setIsTranscribing(true);
    try {
      let uploadBlob = rawBlob;
      let filename = 'answer.webm';
      try {
        uploadBlob = await encodeBlobToWav(rawBlob, 16000);
        filename = 'answer.wav';
      } catch {
        // Fallback to raw WebM if browser AudioContext decoding fails
      }

      const previewUrl = URL.createObjectURL(uploadBlob);
      setRecordedAudioUrl(previewUrl);

      const formData = new FormData();
      formData.append('audio', uploadBlob, filename);
      formData.append('language', interview.language);
      formData.append('browser_transcript', liveTranscriptRef.current || '');

      const { data } = await api.post('/api/speech/transcribe', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });

      setAudioRef(data.audio_reference || '');
      if (data.transcript) {
        setTranscript(data.transcript);
      } else if (liveTranscriptRef.current) {
        setTranscript(liveTranscriptRef.current);
      }
      if (data.warning) {
        setSttWarning(data.warning);
      }
    } catch (err) {
      setSttWarning(err.response?.data?.detail || 'Speech recognition failed. You can retry speaking or type your answer below.');
      if (liveTranscriptRef.current) {
        setTranscript(liveTranscriptRef.current);
      }
    } finally {
      setIsTranscribing(false);
    }
  };

  const handleRetryAnswer = () => {
    setTranscript('');
    setLivePreview('');
    setRecordedAudioUrl('');
    setAudioRef('');
    setSttWarning('');
  };

  const handleSubmitAnswer = async () => {
    const cleanText = transcript.trim();
    if (!cleanText) {
      setError('Please record a voice answer or enter text before submitting.');
      return;
    }
    setError('');
    setIsSubmitting(true);
    const currentQ = interview.questions[currentIndex];
    const spent = Math.max(1, Math.round((Date.now() - questionStartTimeRef.current) / 1000));

    try {
      const { data } = await api.post(`/api/interviews/${interviewId}/submit-answer`, {
        question_id: currentQ.id,
        answer_text: cleanText,
        audio_reference: audioRef || null,
        time_spent_seconds: spent,
      });

      setLastEvaluation({
        questionIndex: currentIndex + 1,
        score: data.score,
        feedback: data.evaluation?.feedback,
      });

      const isLast = currentIndex + 1 >= interview.questions.length;
      if (isLast) {
        await handleCompleteInterview();
      } else {
        const nextIdx = currentIndex + 1;
        setCurrentIndex(nextIdx);
        setTranscript('');
        setLivePreview('');
        setRecordedAudioUrl('');
        setAudioRef('');
        setSttWarning('');
        questionStartTimeRef.current = Date.now();
        await speakText(interview.questions[nextIdx].question_text);
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to submit answer. Please try again.');
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleCompleteInterview = async () => {
    if (isCompleting) return;
    setIsCompleting(true);
    cleanupAudio();
    try {
      await api.post(`/api/interviews/${interviewId}/complete`);
      if (interview?.closing_text) {
        await speakWithBrowserTTS(interview.closing_text, interview.language);
      }
      navigate(`/results/${interviewId}`);
    } catch (err) {
      setError(err.response?.data?.detail || 'Could not finalize interview.');
      setIsCompleting(false);
    }
  };

  const formatTime = (secs) => {
    const m = Math.floor(secs / 60);
    const s = secs % 60;
    return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`;
  };

  if (loading) {
    return (
      <SidebarLayout title="Voice Interview" subtitle="Loading interview room...">
        <div className="bg-white rounded-2xl border border-slate-200 p-12 text-center text-sm text-slate-500">
          Preparing your multilingual interview room...
        </div>
      </SidebarLayout>
    );
  }

  if (!interview) {
    return (
      <SidebarLayout title="Voice Interview" subtitle="Session error">
        <div className="bg-rose-50 border border-rose-200 rounded-2xl p-6 text-rose-700 text-sm">
          {error || 'Interview not found.'}
        </div>
      </SidebarLayout>
    );
  }

  const questions = interview.questions || [];
  const currentQ = questions[currentIndex] || {};
  const progressPct = Math.round(((currentIndex + 1) / Math.max(1, questions.length)) * 100);

  return (
    <SidebarLayout
      title={`Voice Interview — ${interview.job_role}`}
      subtitle={`Language: ${interview.language} · ${interview.interview_type} · ${interview.difficulty}`}
    >
      {!started ? (
        <div className="max-w-2xl mx-auto bg-white rounded-2xl border border-slate-200 p-8 shadow-sm text-center space-y-5">
          <div className="w-16 h-16 mx-auto rounded-2xl bg-brand-100 text-brand-700 flex items-center justify-center">
            <Mic className="w-8 h-8" />
          </div>
          <h2 className="text-2xl font-bold text-slate-900">Ready to Begin Your Voice Interview?</h2>
          <p className="text-sm text-slate-600 leading-relaxed">
            The AI interviewer will greet you and speak <strong>{questions.length} personalized questions</strong> in{' '}
            <strong>{interview.language}</strong>. Ensure your microphone and speakers are enabled. A text-answer fallback is also available if your microphone is unavailable.
          </p>
          <div className="bg-slate-50 rounded-xl p-4 text-left text-xs text-slate-600 space-y-1">
            <p><strong>Role:</strong> {interview.job_role}</p>
            <p><strong>Language:</strong> {interview.language} ({interview.language_meta?.locale})</p>
            <p><strong>Duration:</strong> {interview.duration_minutes} minutes</p>
          </div>
          <button
            type="button"
            onClick={handleStartInterview}
            className="inline-flex items-center gap-2 px-8 py-3.5 rounded-xl bg-brand-600 hover:bg-brand-700 text-white font-semibold text-base shadow-lg shadow-brand-600/25"
          >
            <Mic className="w-5 h-5" />
            <span>Start Interview</span>
          </button>
        </div>
      ) : (
        <div className="space-y-6 max-w-4xl mx-auto">
          {/* Top Progress & Timer */}
          <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm flex flex-wrap items-center justify-between gap-4">
            <div className="flex-1 min-w-[200px]">
              <div className="flex items-center justify-between text-xs font-semibold text-slate-600 mb-1.5">
                <span>
                  Question {currentIndex + 1} of {questions.length}
                </span>
                <span>{progressPct}%</span>
              </div>
              <div className="w-full h-2.5 bg-slate-100 rounded-full overflow-hidden">
                <div
                  className="h-full bg-brand-600 transition-all duration-300"
                  style={{ width: `${progressPct}%` }}
                />
              </div>
            </div>

            <div className="flex items-center gap-3">
              <div
                className={`inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-sm font-bold ${
                  secondsLeft < 120 ? 'bg-rose-50 text-rose-700' : 'bg-slate-100 text-slate-800'
                }`}
              >
                <Clock className="w-4 h-4" />
                <span>{formatTime(secondsLeft)}</span>
              </div>
              <button
                type="button"
                disabled={isCompleting}
                onClick={handleCompleteInterview}
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-rose-600 hover:bg-rose-700 text-white text-xs font-semibold"
              >
                <Flag className="w-3.5 h-3.5" />
                <span>End Interview</span>
              </button>
            </div>
          </div>

          {error && (
            <div className="p-4 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-sm flex items-start gap-2.5">
              <AlertCircle className="w-5 h-5 shrink-0 mt-0.5" />
              <span>{error}</span>
            </div>
          )}

          {lastEvaluation && (
            <div className="p-4 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-900 text-sm flex items-center justify-between gap-4">
              <div className="flex items-center gap-2">
                <CheckCircle2 className="w-5 h-5 text-emerald-600 shrink-0" />
                <span>
                  <strong>Question {lastEvaluation.questionIndex} Scored: {lastEvaluation.score}/100</strong> —{' '}
                  {lastEvaluation.feedback}
                </span>
              </div>
            </div>
          )}

          {/* Question Card */}
          <div className="bg-slate-900 text-white rounded-2xl p-6 sm:p-8 shadow-lg">
            <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
              <span className="px-3 py-1 rounded-full bg-brand-500/30 border border-brand-400/40 text-indigo-200 text-xs font-semibold">
                {currentQ.category} · {currentQ.target_skill}
              </span>
              <button
                type="button"
                disabled={isSpeakingAI}
                onClick={() => speakText(currentQ.question_text)}
                className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-xl bg-white/10 hover:bg-white/20 text-xs font-semibold transition-colors"
              >
                <Volume2 className={`w-4 h-4 ${isSpeakingAI ? 'animate-pulse text-emerald-300' : ''}`} />
                <span>{isSpeakingAI ? 'AI Speaking...' : 'Replay Question Voice'}</span>
              </button>
            </div>
            <h2 className="text-lg sm:text-2xl font-semibold leading-relaxed">
              {currentQ.question_text}
            </h2>
          </div>

          {/* Voice Recording Controls */}
          <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <div className="flex items-center gap-3">
                {!isRecording ? (
                  <button
                    type="button"
                    disabled={isTranscribing || isSubmitting}
                    onClick={startRecording}
                    className="inline-flex items-center gap-2 px-5 py-3 rounded-xl bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white font-semibold text-sm shadow-sm"
                  >
                    <Mic className="w-4 h-4" />
                    <span>Start Recording</span>
                  </button>
                ) : (
                  <button
                    type="button"
                    onClick={stopRecording}
                    className="inline-flex items-center gap-2 px-5 py-3 rounded-xl bg-rose-600 hover:bg-rose-700 text-white font-semibold text-sm shadow-sm animate-pulse"
                  >
                    <Square className="w-4 h-4 fill-current" />
                    <span>Stop Recording</span>
                  </button>
                )}

                <button
                  type="button"
                  onClick={handleRetryAnswer}
                  disabled={isRecording || isTranscribing}
                  className="inline-flex items-center gap-1.5 px-4 py-3 rounded-xl border border-slate-300 hover:bg-slate-50 text-slate-700 text-sm font-medium"
                >
                  <RotateCcw className="w-4 h-4" />
                  <span>Retry</span>
                </button>
              </div>

              <button
                type="button"
                onClick={() => setShowTextFallback((v) => !v)}
                className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-600 hover:text-brand-600"
              >
                <Keyboard className="w-4 h-4" />
                <span>{showTextFallback ? 'Hide Text Editor' : 'Type Answer Fallback'}</span>
              </button>
            </div>

            {/* Waveform & Recording Indicator */}
            {isRecording && (
              <div className="p-4 rounded-xl bg-rose-50 border border-rose-200 flex items-center justify-between gap-4">
                <div className="flex items-center gap-3">
                  <span className="w-3 h-3 rounded-full bg-rose-600 animate-ping" />
                  <span className="text-sm font-semibold text-rose-800">
                    Recording in {interview.language}... Speak clearly into your microphone
                  </span>
                </div>
                <div className="flex items-end gap-1 h-7">
                  {[0.4, 0.7, 1, 0.8, 0.5, 0.9, 0.6].map((mult, idx) => (
                    <span
                      key={idx}
                      className="w-1.5 rounded-full bg-rose-500 transition-all"
                      style={{ height: `${Math.max(20, Math.min(100, audioLevel * mult))}%` }}
                    />
                  ))}
                </div>
              </div>
            )}

            {isTranscribing && (
              <div className="flex items-center gap-2 text-sm text-brand-700 font-medium">
                <Loader2 className="w-4 h-4 animate-spin" />
                <span>Converting speech to text ({interview.language})...</span>
              </div>
            )}

            {sttWarning && (
              <div className="p-3 rounded-xl bg-amber-50 border border-amber-200 text-amber-800 text-xs">
                {sttWarning}
              </div>
            )}

            {recordedAudioUrl && (
              <div className="bg-slate-50 rounded-xl p-3 border border-slate-200">
                <p className="text-xs font-semibold text-slate-500 mb-1.5">Your Recorded Audio Playback</p>
                <audio controls src={recordedAudioUrl} className="w-full h-9" />
              </div>
            )}

            {/* Recognized Answer / Editable Transcript */}
            <div>
              <label className="block text-sm font-semibold text-slate-700 mb-1.5">
                {showTextFallback ? 'Your Answer (Voice Transcript / Text Fallback)' : 'Recognized Speech Transcript'}
              </label>
              {isRecording && livePreview && (
                <p className="text-xs text-slate-500 italic mb-2">Live preview: {livePreview}</p>
              )}
              <textarea
                rows={4}
                value={transcript}
                onChange={(e) => setTranscript(e.target.value)}
                readOnly={!showTextFallback && !sttWarning && !micDenied && isRecording}
                placeholder={
                  micDenied || showTextFallback
                    ? `Type your answer in ${interview.language}...`
                    : 'Your recognized spoken answer will appear here after you stop recording (you can also edit or enable text fallback).'
                }
                className="w-full px-4 py-3 rounded-xl border border-slate-300 focus:ring-2 focus:ring-brand-500 outline-none text-sm"
              />
            </div>

            <div className="flex justify-end">
              <button
                type="button"
                disabled={isRecording || isTranscribing || isSubmitting || isCompleting}
                onClick={handleSubmitAnswer}
                className="inline-flex items-center gap-2 px-6 py-3 rounded-xl bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 text-white font-semibold text-sm shadow-sm"
              >
                {isSubmitting ? (
                  <>
                    <Loader2 className="w-4 h-4 animate-spin" />
                    <span>Evaluating Answer...</span>
                  </>
                ) : (
                  <>
                    <Send className="w-4 h-4" />
                    <span>
                      {currentIndex + 1 >= questions.length ? 'Submit & Finish Interview' : 'Submit & Next Question'}
                    </span>
                  </>
                )}
              </button>
            </div>
          </div>
        </div>
      )}
    </SidebarLayout>
  );
}
