'use client';

import { Suspense, useCallback, useEffect, useMemo, useRef, useState, type ChangeEvent } from 'react';
import Link from 'next/link';
import { useRouter, useSearchParams } from 'next/navigation';
import {
  AlertTriangle,
  ArrowLeft,
  Check,
  CheckCircle2,
  ChevronRight,
  CircleAlert,
  Clock3,
  Gauge,
  Keyboard,
  Loader2,
  MessageSquarePlus,
  Mic,
  Pause,
  RefreshCw,
  SlidersHorizontal,
  Sparkles,
  Upload,
  Volume2,
  VolumeX,
  X,
} from 'lucide-react';
import { Badge, PrimaryButton, SecondaryButton } from '@/components/layout/AppShell';
import { QuestionStarRating } from '@/components/questions/QuestionStarRating';
import { apiClient, ApiError, getAccessToken } from '@/lib/apiClient';
import type {
  DeliveryMetrics,
  InterviewSessionDetail,
  SessionQuestionItem,
} from '@/lib/types';

type RoomMode = 'ready' | 'recording' | 'uploading' | 'review';

interface AudioUploadResponse {
  answerId?: number;
  transcript?:
    | string
    | {
        rawText?: string | null;
        editedText?: string | null;
        text?: string | null;
        transcriptText?: string | null;
      }
    | null;
  transcriptText?: string | null;
  deliveryMetrics?: (DeliveryMetrics & { speakingRateWpm?: number | null }) | null;
  delivery_metrics?: (DeliveryMetrics & { speakingRateWpm?: number | null }) | null;
  warning?: string | null;
}

function extractTranscriptText(res: AudioUploadResponse | null | undefined): string {
  if (!res) return '';
  if (typeof res.transcript === 'string') return res.transcript;
  if (res.transcript && typeof res.transcript === 'object') {
    if (typeof res.transcript.editedText === 'string' && res.transcript.editedText.trim()) {
      return res.transcript.editedText;
    }
    if (typeof res.transcript.rawText === 'string' && res.transcript.rawText.trim()) {
      return res.transcript.rawText;
    }
    if (typeof res.transcript.transcriptText === 'string' && res.transcript.transcriptText.trim()) {
      return res.transcript.transcriptText;
    }
    if (typeof res.transcript.text === 'string' && res.transcript.text.trim()) {
      return res.transcript.text;
    }
  }
  if (typeof res.transcriptText === 'string') return res.transcriptText;
  return '';
}

function extractDelivery(res: AudioUploadResponse | null | undefined): DeliveryMetrics | null {
  if (!res) return null;
  const raw = res.deliveryMetrics ?? res.delivery_metrics ?? null;
  if (!raw) return null;
  return {
    ...raw,
    wpm: raw.wpm ?? raw.speakingRateWpm ?? null,
  };
}

function formatTimer(totalSec: number): string {
  const safe = Math.max(0, Math.floor(totalSec));
  return `${String(Math.floor(safe / 60)).padStart(2, '0')}:${String(safe % 60).padStart(2, '0')}`;
}

function formatDifficulty(difficulty?: string | null): string {
  switch (difficulty) {
    case 'EASY':
      return 'Dễ';
    case 'MEDIUM':
      return 'Trung bình';
    case 'HARD':
      return 'Khó';
    default:
      return difficulty || '';
  }
}

function formatSessionMode(mode?: string | null): string {
  switch (mode) {
    case 'STANDARD':
      return 'Tiêu chuẩn';
    case 'CUSTOM':
      return 'Tùy chỉnh';
    default:
      return mode || '';
  }
}

function pickSupportedMimeType(): string {
  if (typeof window === 'undefined' || typeof MediaRecorder === 'undefined') {
    return 'audio/webm';
  }
  const candidates = [
    'audio/webm;codecs=opus',
    'audio/webm',
    'audio/ogg;codecs=opus',
    'audio/mp4',
  ];
  for (const mime of candidates) {
    if (MediaRecorder.isTypeSupported(mime)) {
      return mime;
    }
  }
  return 'audio/webm';
}

function RoomLoadingFallback() {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-[#F7F9FF] px-5 text-center text-[#18223F]">
      <Loader2 size={32} className="animate-spin text-[#4557DB]" />
      <p className="mt-4 text-sm font-semibold">Đang chuẩn bị phòng phỏng vấn…</p>
    </div>
  );
}

function InterviewRoomContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const sessionIdParam = searchParams.get('sessionId');
  const sessionId = sessionIdParam ? Number(sessionIdParam) : NaN;
  const hasValidSessionId = Number.isInteger(sessionId) && sessionId > 0;

  // Session data
  const [session, setSession] = useState<InterviewSessionDetail | null>(null);
  const [loadingSession, setLoadingSession] = useState(true);
  const [loadError, setLoadError] = useState('');

  // Active question & interaction state
  const [index, setIndex] = useState(0);
  const [mode, setMode] = useState<RoomMode>('ready');
  const [seconds, setSeconds] = useState(0);
  const [elapsed, setElapsed] = useState(0);
  const [transcript, setTranscript] = useState('');
  const [deliveryPreview, setDeliveryPreview] = useState<DeliveryMetrics | null>(null);
  const [voiceMenuOpen, setVoiceMenuOpen] = useState(false);
  const voiceMenuRef = useRef<HTMLDivElement | null>(null);

  // Action states & feedback
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [savingAnswer, setSavingAnswer] = useState(false);
  const [requestingFollowUp, setRequestingFollowUp] = useState(false);
  const [completing, setCompleting] = useState(false);
  const [exitOpen, setExitOpen] = useState(false);
  const [permission, setPermission] = useState<'unknown' | 'granted' | 'denied'>('unknown');

  // Neural TTS (Edge TTS via Backend) with browser speechSynthesis fallback
  const [ttsSupported] = useState(true);
  const [ttsAutoRead, setTtsAutoRead] = useState(false);
  const [ttsVoice, setTtsVoice] = useState<'vi-VN-HoaiMyNeural' | 'vi-VN-NamMinhNeural'>('vi-VN-HoaiMyNeural');
  const [ttsRate, setTtsRate] = useState<'-10%' | '+0%' | '+10%' | '+20%'>('+10%');
  const [ttsLoading, setTtsLoading] = useState(false);
  const [isSpeaking, setIsSpeaking] = useState(false);

  const ttsAudioRef = useRef<HTMLAudioElement | null>(null);
  const ttsAbortRef = useRef<AbortController | null>(null);
  const ttsCacheRef = useRef<Map<string, string>>(new Map());
  const ttsPendingRef = useRef<Map<string, Promise<string>>>(new Map());

  // MediaRecorder & live audio visualizer refs
  const recorderRef = useRef<MediaRecorder | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const recordingSecondsRef = useRef<number>(0);
  const audioFileInputRef = useRef<HTMLInputElement | null>(null);
  const audioCtxRef = useRef<AudioContext | null>(null);
  const rafRef = useRef<number | null>(null);
  const lastSoundAtRef = useRef<number>(0);

  // Live microphone visualizer state (24 real-time bars)
  const [liveBars, setLiveBars] = useState<number[]>(() => Array(24).fill(0.08));
  const [micLevel, setMicLevel] = useState(0);
  const [hasAudioSignal, setHasAudioSignal] = useState(false);

  const questions = session?.questions ?? [];
  const currentQuestion: SessionQuestionItem | undefined = questions[index];
  const isLastQuestion = questions.length > 0 && index >= questions.length - 1;

  // Revoke cached Neural TTS audio URLs on unmount
  useEffect(() => {
    const cache = ttsCacheRef.current;
    return () => {
      ttsAbortRef.current?.abort();
      if (ttsAudioRef.current) {
        ttsAudioRef.current.pause();
        ttsAudioRef.current = null;
      }
      cache.forEach((url) => URL.revokeObjectURL(url));
      cache.clear();
    };
  }, []);

  const stopSpeaking = useCallback(() => {
    ttsAbortRef.current?.abort();
    ttsAbortRef.current = null;
    if (ttsAudioRef.current) {
      ttsAudioRef.current.pause();
      ttsAudioRef.current.currentTime = 0;
      ttsAudioRef.current = null;
    }
    if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
      window.speechSynthesis.cancel();
    }
    setTtsLoading(false);
    setIsSpeaking(false);
  }, []);

  const speakWithBrowserFallback = useCallback((text: string) => {
    if (typeof window === 'undefined' || !('speechSynthesis' in window) || !text.trim()) {
      setIsSpeaking(false);
      return;
    }
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = 'vi-VN';
    utterance.rate = 1.0;
    utterance.onstart = () => setIsSpeaking(true);
    utterance.onend = () => setIsSpeaking(false);
    utterance.onerror = () => setIsSpeaking(false);
    window.speechSynthesis.speak(utterance);
  }, []);

  // Fetch (or reuse cached / in-flight) Neural TTS audio URL for a given text
  const fetchTtsUrl = useCallback(
    async (text: string, signal?: AbortSignal): Promise<string> => {
      const cleaned = text.trim();
      const cacheKey = `${ttsVoice}::${ttsRate}::${cleaned}`;
      const cached = ttsCacheRef.current.get(cacheKey);
      if (cached) return cached;

      const inflight = ttsPendingRef.current.get(cacheKey);
      if (inflight) return inflight;

      const promise = (async () => {
        const token = getAccessToken();
        const res = await fetch(`${apiClient.baseUrl}/speech/tts`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            ...(token ? { Authorization: `Bearer ${token}` } : {}),
          },
          body: JSON.stringify({ text: cleaned, voice: ttsVoice, rate: ttsRate }),
          signal,
        });
        if (!res.ok) {
          throw new Error(`TTS HTTP ${res.status}`);
        }
        const blob = await res.blob();
        const url = URL.createObjectURL(blob);
        ttsCacheRef.current.set(cacheKey, url);
        return url;
      })();

      ttsPendingRef.current.set(cacheKey, promise);
      try {
        return await promise;
      } finally {
        ttsPendingRef.current.delete(cacheKey);
      }
    },
    [ttsVoice, ttsRate]
  );

  const speakText = useCallback(
    async (text: string) => {
      if (typeof window === 'undefined' || !text.trim()) {
        return;
      }
      stopSpeaking();

      let audioUrl: string;
      setTtsLoading(true);
      const controller = new AbortController();
      ttsAbortRef.current = controller;
      try {
        audioUrl = await fetchTtsUrl(text);
        if (controller.signal.aborted) {
          setTtsLoading(false);
          return;
        }
      } catch {
        setTtsLoading(false);
        speakWithBrowserFallback(text);
        return;
      }
      setTtsLoading(false);

      const audio = new Audio(audioUrl);
      ttsAudioRef.current = audio;
      audio.onplay = () => setIsSpeaking(true);
      audio.onended = () => {
        setIsSpeaking(false);
        if (ttsAudioRef.current === audio) ttsAudioRef.current = null;
      };
      audio.onerror = () => {
        setIsSpeaking(false);
        if (ttsAudioRef.current === audio) ttsAudioRef.current = null;
        speakWithBrowserFallback(text);
      };
      try {
        await audio.play();
      } catch {
        setIsSpeaking(false);
      }
    },
    [fetchTtsUrl, stopSpeaking, speakWithBrowserFallback]
  );

  // Fetch session detail
  const loadSession = useCallback(async () => {
    if (!hasValidSessionId) {
      setLoadingSession(false);
      setLoadError('Không tìm thấy mã phiên phỏng vấn hợp lệ trong đường dẫn.');
      return;
    }

    setLoadingSession(true);
    setLoadError('');
    try {
      const data = await apiClient.get<InterviewSessionDetail>(`/sessions/${sessionId}`);
      setSession(data);
      const list = Array.isArray(data.questions) ? data.questions : [];
      if (list.length > 0) {
        const firstUnanswered = list.findIndex((q) => !q.answered);
        const startIdx = firstUnanswered >= 0 ? firstUnanswered : 0;
        setIndex(startIdx);
        const existingText = list[startIdx]?.transcriptText ?? '';
        setTranscript(existingText);
        setMode(existingText ? 'review' : 'ready');
      }
    } catch (err) {
      setLoadError(
        err instanceof ApiError
          ? err.message
          : 'Không thể tải thông tin buổi phỏng vấn. Vui lòng thử lại hoặc tạo buổi mới.'
      );
    } finally {
      setLoadingSession(false);
    }
  }, [hasValidSessionId, sessionId]);

  useEffect(() => {
    void loadSession();
  }, [loadSession]);

  // Session elapsed timer + recording timer
  useEffect(() => {
    if (!session || session.status === 'COMPLETED' || session.status === 'PROCESSING') {
      return;
    }
    const timer = window.setInterval(() => {
      setElapsed((prev) => prev + 1);
      if (mode === 'recording') {
        setSeconds((prev) => {
          const next = prev + 1;
          recordingSecondsRef.current = next;
          return next;
        });
      }
    }, 1000);
    return () => window.clearInterval(timer);
  }, [session, mode]);

  // Auto-read question when TTS auto-read is enabled and question changes
  useEffect(() => {
    stopSpeaking();
    if (ttsAutoRead && currentQuestion?.questionText && mode === 'ready') {
      speakText(currentQuestion.questionText);
    }
  }, [currentQuestion?.sessionQuestionId, currentQuestion?.questionText, ttsAutoRead, mode, speakText, stopSpeaking]);

  // Prefetch Neural TTS for the entire session (current question first, then remaining 1-by-1)
  useEffect(() => {
    if (questions.length === 0) return;
    let cancelled = false;
    const ordered: string[] = [];
    for (let i = index; i < questions.length; i++) {
      const t = questions[i]?.questionText?.trim();
      if (t) ordered.push(t);
    }
    for (let i = 0; i < index; i++) {
      const t = questions[i]?.questionText?.trim();
      if (t) ordered.push(t);
    }
    (async () => {
      for (const text of ordered) {
        if (cancelled) break;
        try {
          await fetchTtsUrl(text);
        } catch {
          // Ignore prefetch errors; playback handles fallback cleanly
        }
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [questions, index, fetchTtsUrl]);

  const stopAudioVisualizer = useCallback(() => {
    if (rafRef.current != null) {
      window.cancelAnimationFrame(rafRef.current);
      rafRef.current = null;
    }
    if (audioCtxRef.current) {
      void audioCtxRef.current.close().catch(() => {});
      audioCtxRef.current = null;
    }
    setLiveBars(Array(24).fill(0.08));
    setMicLevel(0);
    setHasAudioSignal(false);
  }, []);

  const startAudioVisualizer = useCallback(
    (stream: MediaStream) => {
      stopAudioVisualizer();
      if (typeof window === 'undefined') return;
      const AudioCtx =
        window.AudioContext ||
        (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
      if (!AudioCtx) return;

      try {
        const ctx = new AudioCtx();
        const source = ctx.createMediaStreamSource(stream);
        const analyser = ctx.createAnalyser();
        analyser.fftSize = 128;
        analyser.smoothingTimeConstant = 0.72;
        source.connect(analyser);
        audioCtxRef.current = ctx;

        const freqData = new Uint8Array(analyser.frequencyBinCount);
        const timeData = new Uint8Array(analyser.fftSize);
        lastSoundAtRef.current = 0;

        const tick = () => {
          analyser.getByteFrequencyData(freqData);
          analyser.getByteTimeDomainData(timeData);

          // Compute RMS amplitude from time-domain samples
          let sumSq = 0;
          for (let i = 0; i < timeData.length; i += 1) {
            const norm = (timeData[i] - 128) / 128;
            sumSq += norm * norm;
          }
          const rms = Math.sqrt(sumSq / timeData.length);
          const pct = Math.min(100, Math.round(rms * 320));

          const now = performance.now();
          if (rms > 0.015) {
            lastSoundAtRef.current = now;
          }
          const active = lastSoundAtRef.current > 0 && now - lastSoundAtRef.current < 2500;

          // Build 24 symmetric-feeling voice frequency bars
          const nextBars: number[] = [];
          for (let i = 0; i < 24; i += 1) {
            const binIdx = Math.min(freqData.length - 1, 1 + i);
            const val = freqData[binIdx] / 255;
            nextBars.push(Math.max(0.08, Math.min(1, val * 1.25)));
          }

          setLiveBars(nextBars);
          setMicLevel(pct);
          setHasAudioSignal(active);
          rafRef.current = window.requestAnimationFrame(tick);
        };

        rafRef.current = window.requestAnimationFrame(tick);
      } catch {
        // Ignore visualizer init failure; recording still proceeds normally
      }
    },
    [stopAudioVisualizer]
  );

  // Cleanup media stream, visualizer & TTS on unmount
  useEffect(() => {
    return () => {
      stopAudioVisualizer();
      streamRef.current?.getTracks().forEach((track) => track.stop());
      if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
        window.speechSynthesis.cancel();
      }
    };
  }, [stopAudioVisualizer]);

  const handleToggleTts = () => {
    if (!ttsSupported || !currentQuestion) return;
    if (isSpeaking) {
      stopSpeaking();
    } else {
      speakText(currentQuestion.questionText);
    }
  };

  const uploadAudioBlob = useCallback(
    async (audioBlob: Blob, fileName: string, targetQuestionId: number) => {
      setMode('uploading');
      setError('');
      setNotice('');
      try {
        const formData = new FormData();
        formData.append('file', audioBlob, fileName);

        const res = await apiClient.upload<AudioUploadResponse>(
          `/sessions/${sessionId}/questions/${targetQuestionId}/audio`,
          formData
        );

        const asrText = extractTranscriptText(res);
        const delivery = extractDelivery(res);
        setTranscript(asrText);
        setDeliveryPreview(delivery);
        setMode('review');
        setNotice(
          asrText
            ? 'Đã chuyển giọng nói thành văn bản. Bạn có thể rà soát và chỉnh sửa nhỏ trước khi lưu.'
            : res?.warning
              ? `Đã tải bản ghi âm lên nhưng chưa trích xuất được văn bản (${res.warning}). Bạn có thể tự nhập câu trả lời ở ô bên dưới.`
              : 'Đã tải bản ghi âm lên nhưng chưa trích xuất được văn bản. Bạn có thể tự nhập câu trả lời ở ô bên dưới.'
        );
      } catch (uploadErr) {
        setError(
          uploadErr instanceof ApiError
            ? uploadErr.message
            : 'Tải lên hoặc nhận dạng giọng nói thất bại. Bạn có thể thử lại hoặc nhập câu trả lời bằng văn bản.'
        );
        setMode('review');
      }
    },
    [sessionId]
  );

  const handleAudioFileSelected = async (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    event.target.value = '';
    if (!file || !currentQuestion || !hasValidSessionId) return;

    if (file.size === 0) {
      setError('Tệp âm thanh trống. Vui lòng chọn tệp khác.');
      return;
    }
    if (file.size > 25 * 1024 * 1024) {
      setError('Tệp âm thanh vượt quá 25MB. Vui lòng chọn tệp ngắn hoặc nhẹ hơn.');
      return;
    }

    stopSpeaking();
    recordingSecondsRef.current = 0;
    setDeliveryPreview(null);
    await uploadAudioBlob(file, file.name || 'answer.webm', currentQuestion.sessionQuestionId);
  };

  const handleStartRecording = async () => {
    if (!currentQuestion || !hasValidSessionId) return;
    setError('');
    setNotice('');
    stopSpeaking();

    try {
      if (!navigator.mediaDevices?.getUserMedia) {
        throw new Error(
          'Trình duyệt này chưa hỗ trợ ghi âm trực tiếp. Bạn có thể tải file ghi âm hoặc nhập câu trả lời bằng văn bản.'
        );
      }

      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;
      setPermission('granted');
      chunksRef.current = [];

      const mimeType = pickSupportedMimeType();
      const targetQuestionId = currentQuestion.sessionQuestionId;
      const mr = MediaRecorder.isTypeSupported(mimeType)
        ? new MediaRecorder(stream, { mimeType })
        : new MediaRecorder(stream);

      recorderRef.current = mr;

      mr.ondataavailable = (event: BlobEvent) => {
        if (event.data && event.data.size > 0) {
          chunksRef.current.push(event.data);
        }
      };

      mr.onstop = async () => {
        stopAudioVisualizer();
        stream.getTracks().forEach((t) => t.stop());
        streamRef.current = null;

        const actualMime = mr.mimeType || mimeType || 'audio/webm';
        const audioBlob = new Blob(chunksRef.current, { type: actualMime });

        if (audioBlob.size === 0) {
          setError('Không ghi nhận được dữ liệu âm thanh. Vui lòng thử lại hoặc nhập văn bản.');
          setMode('review');
          return;
        }

        await uploadAudioBlob(audioBlob, 'answer.webm', targetQuestionId);
      };

      recordingSecondsRef.current = 0;
      setSeconds(0);
      setDeliveryPreview(null);
      mr.start();
      startAudioVisualizer(stream);
      setMode('recording');
    } catch (err) {
      stopAudioVisualizer();
      setPermission('denied');
      setError(
        err instanceof Error
          ? err.message
          : 'Không thể truy cập microphone. Hãy kiểm tra quyền trình duyệt, tải file ghi âm hoặc nhập văn bản.'
      );
      setMode('review');
    }
  };

  const handleStopRecording = () => {
    if (recorderRef.current && recorderRef.current.state !== 'inactive') {
      recorderRef.current.stop();
    } else {
      setMode('review');
    }
  };

  const handleSwitchToTextMode = () => {
    setError('');
    stopSpeaking();
    setMode('review');
  };

  const persistCurrentAnswer = async (): Promise<boolean> => {
    if (!currentQuestion || !hasValidSessionId) return false;
    const trimmed = transcript.trim();
    if (!trimmed) {
      setError('Vui lòng ghi âm hoặc nhập nội dung câu trả lời trước khi lưu.');
      return false;
    }

    const durationSec =
      deliveryPreview?.audioDurationSec != null
        ? Math.round(deliveryPreview.audioDurationSec)
        : recordingSecondsRef.current > 0
          ? recordingSecondsRef.current
          : undefined;

    await apiClient.put<unknown>(
      `/sessions/${sessionId}/questions/${currentQuestion.sessionQuestionId}/answer`,
      {
        transcriptText: trimmed,
        durationSec,
      }
    );

    setSession((prev) => {
      if (!prev) return prev;
      return {
        ...prev,
        questions: prev.questions.map((q) =>
          q.sessionQuestionId === currentQuestion.sessionQuestionId
            ? { ...q, answered: true, transcriptText: trimmed }
            : q
        ),
      };
    });
    return true;
  };

  const handleCompleteSession = async (saveBeforeComplete = false) => {
    if (!hasValidSessionId) return;
    setError('');
    setNotice('');
    stopSpeaking();
    stopAudioVisualizer();
    streamRef.current?.getTracks().forEach((t) => t.stop());

    setCompleting(true);
    try {
      if (saveBeforeComplete && currentQuestion && transcript.trim().length > 0) {
        await persistCurrentAnswer();
      }
      await apiClient.post<unknown>(`/sessions/${sessionId}/complete`);
      router.push(`/report/processing?sessionId=${sessionId}`);
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : 'Không thể gửi yêu cầu kết thúc & chấm điểm lúc này. Vui lòng thử lại.'
      );
      setCompleting(false);
    }
  };

  const handleSaveAndNext = async () => {
    if (!currentQuestion) return;
    setError('');
    setNotice('');
    stopSpeaking();

    setSavingAnswer(true);
    try {
      const ok = await persistCurrentAnswer();
      if (!ok) {
        setSavingAnswer(false);
        return;
      }

      if (isLastQuestion) {
        setSavingAnswer(false);
        await handleCompleteSession(false);
        return;
      }

      const nextIndex = index + 1;
      const nextQuestion = questions[nextIndex];
      setIndex(nextIndex);
      setTranscript(nextQuestion?.transcriptText ?? '');
      setDeliveryPreview(null);
      setSeconds(0);
      recordingSecondsRef.current = 0;
      setMode(nextQuestion?.transcriptText ? 'review' : 'ready');
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : 'Không thể lưu câu trả lời. Vui lòng thử lại.'
      );
    } finally {
      setSavingAnswer(false);
    }
  };

  const handleRequestFollowUp = async () => {
    if (!currentQuestion || !hasValidSessionId) return;
    setError('');
    setNotice('');
    stopSpeaking();

    if (!transcript.trim() && !currentQuestion.answered) {
      setError('Hãy trả lời câu hỏi hiện tại trước khi mở câu hỏi đào sâu (Follow-up).');
      return;
    }

    setRequestingFollowUp(true);
    try {
      // Save current answer first if present
      if (transcript.trim()) {
        await persistCurrentAnswer();
      }

      const followUpQuestion = await apiClient.post<SessionQuestionItem>(
        `/sessions/${sessionId}/questions/${currentQuestion.sessionQuestionId}/follow-up`
      );

      const nextIndex = index + 1;
      setSession((prev) => {
        if (!prev) return prev;
        const updated = prev.questions.map((q) =>
          q.sessionQuestionId === currentQuestion.sessionQuestionId
            ? { ...q, hasFollowUpAvailable: false, answered: true }
            : q
        );
        const alreadyExists = updated.some(
          (q) => q.sessionQuestionId === followUpQuestion.sessionQuestionId
        );
        if (!alreadyExists) {
          updated.splice(nextIndex, 0, followUpQuestion);
        }
        return {
          ...prev,
          questions: updated,
        };
      });

      setIndex(nextIndex);
      setTranscript('');
      setDeliveryPreview(null);
      setSeconds(0);
      recordingSecondsRef.current = 0;
      setMode('ready');
      setNotice('AI Interviewer đã mở một câu hỏi đào sâu (Follow-up) cho câu trả lời vừa rồi.');
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : 'Không thể tạo câu hỏi đào sâu (Follow-up) lúc này.'
      );
    } finally {
      setRequestingFollowUp(false);
    }
  };

  const handleExitToDashboard = () => {
    stopSpeaking();
    stopAudioVisualizer();
    streamRef.current?.getTracks().forEach((t) => t.stop());
    router.push('/dashboard');
  };

  // Close voice settings popover on outside click or Escape
  useEffect(() => {
    if (!voiceMenuOpen) return;
    const handlePointerDown = (e: MouseEvent) => {
      if (voiceMenuRef.current && !voiceMenuRef.current.contains(e.target as Node)) {
        setVoiceMenuOpen(false);
      }
    };
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setVoiceMenuOpen(false);
    };
    document.addEventListener('mousedown', handlePointerDown);
    document.addEventListener('keydown', handleKeyDown);
    return () => {
      document.removeEventListener('mousedown', handlePointerDown);
      document.removeEventListener('keydown', handleKeyDown);
    };
  }, [voiceMenuOpen]);

  // Keyboard shortcut: Space to start/stop recording when not typing
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.code !== 'Space' || e.repeat || exitOpen || voiceMenuOpen) return;
      const target = e.target as HTMLElement | null;
      const tag = target?.tagName;
      if (
        tag === 'TEXTAREA' ||
        tag === 'INPUT' ||
        tag === 'SELECT' ||
        tag === 'BUTTON' ||
        target?.isContentEditable
      ) {
        return;
      }
      if (mode === 'ready') {
        e.preventDefault();
        void handleStartRecording();
      } else if (mode === 'recording') {
        e.preventDefault();
        handleStopRecording();
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  });

  const handleSelectQuestion = (targetIdx: number) => {
    if (
      targetIdx === index ||
      mode === 'recording' ||
      mode === 'uploading' ||
      savingAnswer ||
      requestingFollowUp ||
      completing
    ) {
      return;
    }
    const targetQ = questions[targetIdx];
    if (!targetQ || (!targetQ.answered && targetIdx > index)) return;
    stopSpeaking();
    setError('');
    setNotice('');
    setIndex(targetIdx);
    setTranscript(targetQ.transcriptText ?? '');
    setDeliveryPreview(null);
    setSeconds(0);
    recordingSecondsRef.current = 0;
    setMode(targetQ.transcriptText ? 'review' : 'ready');
  };

  const sessionSubtitle = useMemo(() => {
    if (!session) return '';
    const parts = [
      session.sessionMode === 'CUSTOM'
        ? session.title || 'Buổi phỏng vấn tự nhập (CUSTOM)'
        : session.positionName || 'Phỏng vấn chuẩn',
      session.level,
      session.interviewTypeName || (session.sessionMode === 'CUSTOM' ? 'Custom Snapshot' : ''),
    ].filter(Boolean);
    return parts.join(' · ');
  }, [session]);

  const answeredCount = useMemo(
    () => questions.filter((q) => q.answered).length,
    [questions]
  );

  // Loading state
  if (loadingSession) {
    return <RoomLoadingFallback />;
  }

  // Missing sessionId or fetch error
  if (loadError || !session || questions.length === 0) {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center bg-[#F7F9FF] px-5 py-12 text-center text-[#18223F]">
        <div className="w-full max-w-md rounded-3xl border border-[#DFE6F5] bg-white p-8 shadow-sm">
          <span className="mx-auto grid h-14 w-14 place-items-center rounded-2xl bg-[#FFF0F1] text-[#C94C5C]">
            <AlertTriangle size={26} />
          </span>
          <h1 className="mt-5 text-xl font-extrabold">Không thể mở phòng phỏng vấn</h1>
          <p className="mt-2 text-xs leading-6 text-[#657493]">
            {loadError ||
              'Phiên phỏng vấn chưa có câu hỏi nào hoặc đường dẫn không chứa sessionId hợp lệ.'}
          </p>
          <div className="mt-6 flex flex-wrap justify-center gap-2">
            {hasValidSessionId && (
              <SecondaryButton onClick={() => void loadSession()}>
                <RefreshCw size={14} /> Thử lại
              </SecondaryButton>
            )}
            <PrimaryButton href="/interview/setup">
              Tạo buổi phỏng vấn mới <ChevronRight size={15} />
            </PrimaryButton>
          </div>
        </div>
      </div>
    );
  }

  // Already processing or completed
  if (session.status === 'PROCESSING' || session.status === 'COMPLETED') {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center bg-[#F7F9FF] px-5 py-12 text-center text-[#18223F]">
        <div className="w-full max-w-lg rounded-3xl border border-[#DFE6F5] bg-white p-8 shadow-sm">
          <span className="mx-auto grid h-16 w-16 place-items-center rounded-2xl bg-[#E7F7F1] text-[#168267]">
            <CheckCircle2 size={32} />
          </span>
          <div className="mt-4">
            <Badge tone="green">
              {session.status === 'COMPLETED' ? 'Đã hoàn thành' : 'Đang chấm điểm'}
            </Badge>
          </div>
          <h1 className="mt-3 text-2xl font-extrabold">
            Buổi phỏng vấn này đã được nộp để chấm điểm
          </h1>
          <p className="mt-2 text-xs leading-6 text-[#657493]">
            Bạn có thể xem tiến độ chấm điểm hoặc mở báo cáo đánh giá chi tiết ngay bây giờ.
          </p>
          <div className="mt-6 flex flex-wrap justify-center gap-3">
            <PrimaryButton
              href={
                session.status === 'COMPLETED'
                  ? `/report/${session.sessionId}`
                  : `/report/processing?sessionId=${session.sessionId}`
              }
            >
              {session.status === 'COMPLETED' ? 'Xem báo cáo kết quả' : 'Theo dõi tiến độ chấm'}{' '}
              <ChevronRight size={15} />
            </PrimaryButton>
            <SecondaryButton href="/interview/setup">Tạo buổi mới</SecondaryButton>
          </div>
        </div>
      </div>
    );
  }

  const canAskFollowUp =
    Boolean(currentQuestion) &&
    !currentQuestion.isFollowUp &&
    Boolean(currentQuestion.hasFollowUpAvailable) &&
    (mode === 'review' || Boolean(currentQuestion.answered));

  return (
    <div className="min-h-screen bg-[#F7F9FF] text-[#18223F]">
      {/* Top Bar */}
      <header className="sticky top-0 z-20 flex h-16 items-center justify-between border-b border-[#DFE6F5] bg-white/90 px-5 backdrop-blur-xl md:px-8">
        <button
          type="button"
          onClick={() => setExitOpen(true)}
          className="flex items-center gap-3"
        >
          <span className="grid h-9 w-9 place-items-center rounded-xl bg-[#4557DB] text-white shadow-sm">
            <Mic size={19} />
          </span>
          <span className="text-left">
            <span className="block text-sm font-extrabold">Smart Interview</span>
            <span className="hidden text-[10px] font-semibold text-[#8793AD] sm:block">
              Phiên #{session.sessionId} · {formatSessionMode(session.sessionMode)}
            </span>
          </span>
        </button>

        <div className="hidden w-1/3 max-w-xs md:block">
          <p className="mb-1.5 text-center text-xs font-semibold text-[#52617E]">
            Câu {index + 1} / {questions.length}
          </p>
          <div className="h-1.5 overflow-hidden rounded-full bg-[#EEF1FF]">
            <div
              className="h-full rounded-full bg-[#4557DB] transition-all duration-300"
              style={{ width: `${((index + 1) / questions.length) * 100}%` }}
            />
          </div>
        </div>

        <div className="flex items-center gap-2.5">
          <span className="hidden items-center gap-1.5 rounded-xl bg-[#F3F5FA] px-3 py-2 text-xs font-semibold text-[#657493] sm:flex">
            <Clock3 size={14} />
            {formatTimer(elapsed)}
          </span>
          <button
            type="button"
            onClick={() => setExitOpen(true)}
            className="rounded-xl border border-[#DFE6F5] bg-white px-3.5 py-2 text-xs font-semibold text-[#273452] transition hover:border-[#F0D6D9] hover:bg-[#FFF5F6] hover:text-[#B94C59]"
          >
            Thoát
          </button>
        </div>
      </header>

      {/* Main Layout */}
      <main className="mx-auto grid max-w-[1360px] gap-6 px-5 py-6 lg:grid-cols-[minmax(0,1fr)_280px] lg:px-8 xl:px-10">
        <section className="min-w-0">
          {/* Status bar */}
          <div className="mb-4 flex flex-wrap items-center gap-2.5">
            <Badge
              tone={
                mode === 'recording'
                  ? 'red'
                  : mode === 'uploading'
                    ? 'amber'
                    : mode === 'review'
                      ? 'green'
                      : 'teal'
              }
            >
              {mode === 'recording'
                ? 'Đang ghi âm'
                : mode === 'uploading'
                  ? 'Đang chuyển giọng nói thành văn bản…'
                  : mode === 'review'
                    ? 'Rà soát câu trả lời'
                    : 'Đang phỏng vấn'}
            </Badge>
            {sessionSubtitle && (
              <p className="text-xs font-medium text-[#7B88A3]">{sessionSubtitle}</p>
            )}
          </div>

          {/* Main Interview Card */}
          <div className="rounded-3xl border border-[#DFE6F5] bg-gradient-to-b from-[#F6F8FF]/70 via-white to-white shadow-[0_6px_28px_rgba(35,55,105,.04)]">
            {/* Compact AI Interviewer Header */}
            <div className="flex flex-wrap items-center justify-between gap-3 rounded-t-3xl border-b border-[#EDF0F8] bg-[#FAFBFD]/90 px-5 py-4 md:flex-nowrap md:px-6">
              <div className="flex min-w-0 flex-1 items-center gap-3.5">
                <div
                  className={`si-ai-orb relative grid h-10 w-10 shrink-0 place-items-center rounded-full text-white transition ${
                    mode === 'recording' || isSpeaking ? 'si-ai-orb-active' : ''
                  }`}
                >
                  <Sparkles size={17} />
                </div>
                <div className="min-w-0 flex-1">
                  <div className="flex items-center gap-2">
                    <h2 className="shrink-0 text-sm font-bold text-[#18223F]">AI Interviewer</h2>
                    <div
                      className={`si-wave-mini !h-4 shrink-0 ${
                        mode === 'recording' || isSpeaking ? '' : 'opacity-40'
                      }`}
                    >
                      {Array.from({ length: 11 }, (_, i) => (
                        <span
                          key={i}
                          style={{
                            animationDelay: `${i * 45}ms`,
                            height: `${5 + ((i * 7) % 12)}px`,
                            background: i % 3 === 0 ? '#228A96' : '#4557DB',
                          }}
                        />
                      ))}
                    </div>
                  </div>
                  <p className="mt-0.5 truncate text-xs text-[#8793AD]">
                    {mode === 'recording'
                      ? 'Đang lắng nghe…'
                      : mode === 'uploading'
                        ? 'Đang xử lý giọng nói…'
                        : isSpeaking
                          ? 'Đang đọc câu hỏi…'
                          : 'Sẵn sàng phỏng vấn'}
                  </p>
                </div>
              </div>

              {ttsSupported && (
                <div ref={voiceMenuRef} className="relative flex shrink-0 items-center gap-2">
                  <button
                    type="button"
                    onClick={handleToggleTts}
                    disabled={ttsLoading}
                    className={`inline-flex min-w-[114px] items-center justify-center gap-1.5 whitespace-nowrap rounded-xl border px-3 py-1.5 text-xs font-semibold transition ${
                      isSpeaking
                        ? 'border-[#4557DB] bg-[#EEF1FF] text-[#4557DB]'
                        : 'border-[#DFE6F5] bg-white text-[#273452] hover:border-[#B7C3F1]'
                    } disabled:opacity-60`}
                  >
                    {ttsLoading ? (
                      <Loader2 size={14} className="animate-spin" />
                    ) : isSpeaking ? (
                      <VolumeX size={14} />
                    ) : (
                      <Volume2 size={14} />
                    )}
                    {ttsLoading ? 'Đang tạo…' : isSpeaking ? 'Dừng đọc' : 'Đọc câu hỏi'}
                  </button>

                  <button
                    type="button"
                    onClick={() => setVoiceMenuOpen((prev) => !prev)}
                    aria-label="Cài đặt giọng đọc AI"
                    aria-expanded={voiceMenuOpen}
                    title="Cài đặt giọng đọc"
                    className={`grid h-8 w-8 place-items-center rounded-xl border transition ${
                      voiceMenuOpen || ttsAutoRead
                        ? 'border-[#4557DB]/40 bg-[#EEF1FF] text-[#4557DB]'
                        : 'border-[#DFE6F5] bg-white text-[#657493] hover:border-[#B7C3F1] hover:text-[#18223F]'
                    }`}
                  >
                    <SlidersHorizontal size={14} />
                  </button>

                  {voiceMenuOpen && (
                    <div className="absolute right-0 top-full z-30 mt-2 w-64 rounded-2xl border border-[#DFE6F5] bg-white p-4 shadow-[0_14px_36px_rgba(24,34,63,.12)]">
                      <p className="text-xs font-bold text-[#18223F]">Cài đặt giọng đọc AI</p>

                      <div className="mt-3 space-y-3">
                        <label className="block">
                          <span className="mb-1 block text-[11px] font-medium text-[#657493]">
                            Giọng đọc
                          </span>
                          <select
                            aria-label="Chọn giọng đọc"
                            value={ttsVoice}
                            onChange={(e) => {
                              stopSpeaking();
                              setTtsVoice(
                                e.target.value as 'vi-VN-HoaiMyNeural' | 'vi-VN-NamMinhNeural'
                              );
                            }}
                            className="w-full rounded-xl border border-[#DFE6F5] bg-[#FAFBFD] px-2.5 py-2 text-xs font-semibold text-[#18223F] outline-none focus:border-[#4557DB]"
                          >
                            <option value="vi-VN-HoaiMyNeural">Giọng nữ</option>
                            <option value="vi-VN-NamMinhNeural">Giọng nam</option>
                          </select>
                        </label>

                        <label className="block">
                          <span className="mb-1 block text-[11px] font-medium text-[#657493]">
                            Tốc độ đọc
                          </span>
                          <select
                            aria-label="Tốc độ đọc"
                            value={ttsRate}
                            onChange={(e) => {
                              stopSpeaking();
                              setTtsRate(e.target.value as '-10%' | '+0%' | '+10%' | '+20%');
                            }}
                            className="w-full rounded-xl border border-[#DFE6F5] bg-[#FAFBFD] px-2.5 py-2 text-xs font-semibold text-[#18223F] outline-none focus:border-[#4557DB]"
                          >
                            <option value="-10%">Chậm</option>
                            <option value="+0%">Vừa</option>
                            <option value="+10%">Tự nhiên</option>
                            <option value="+20%">Nhanh</option>
                          </select>
                        </label>

                        <div className="flex items-center justify-between border-t border-[#EDF0F8] pt-3">
                          <span className="text-xs font-medium text-[#273452]">
                            Tự động đọc câu mới
                          </span>
                          <button
                            type="button"
                            role="switch"
                            aria-checked={ttsAutoRead}
                            onClick={() => setTtsAutoRead((prev) => !prev)}
                            className={`relative inline-flex h-5 w-9 shrink-0 items-center rounded-full transition ${
                              ttsAutoRead ? 'bg-[#228A96]' : 'bg-[#D6DFEE]'
                            }`}
                          >
                            <span
                              className={`inline-block h-3.5 w-3.5 rounded-full bg-white shadow-sm transition-transform ${
                                ttsAutoRead ? 'translate-x-[18px]' : 'translate-x-[3px]'
                              }`}
                            />
                          </button>
                        </div>
                      </div>
                    </div>
                  )}
                </div>
              )}
            </div>

            {/* Question Content */}
            {currentQuestion && (
              <div
                key={currentQuestion.sessionQuestionId}
                className="si-question-enter mx-auto max-w-2xl px-5 py-8 md:px-8 md:py-10"
              >
                <div className="mb-4 flex flex-wrap items-center justify-center gap-2">
                  {currentQuestion.isFollowUp && <Badge tone="teal">Câu hỏi đào sâu</Badge>}
                  {currentQuestion.topicName && <Badge>{currentQuestion.topicName}</Badge>}
                  {currentQuestion.difficulty && (
                    <Badge tone="amber">{formatDifficulty(currentQuestion.difficulty)}</Badge>
                  )}
                  <Badge tone="gray">Câu {String(index + 1).padStart(2, '0')}</Badge>
                  {currentQuestion.isFollowUp && !currentQuestion.includeInMainAverage && (
                    <Badge tone="gray">Không tính điểm TB chính</Badge>
                  )}
                </div>

                <h1 className="text-center text-xl font-bold leading-8 text-[#18223F] md:text-[24px] md:leading-9">
                  {currentQuestion.questionText}
                </h1>

                {error && (
                  <div className="mt-5 flex items-start gap-2 rounded-xl border border-[#F0C9CE] bg-[#FFF5F6] p-3 text-xs text-[#B34A58]">
                    <CircleAlert size={16} className="mt-0.5 shrink-0" />
                    <span className="flex-1">{error}</span>
                    <button type="button" onClick={() => setError('')} aria-label="Đóng lỗi">
                      <X size={14} />
                    </button>
                  </div>
                )}

                {notice && (
                  <div className="mt-4 flex items-start gap-2 rounded-xl border border-[#CBECE0] bg-[#E7F7F1] p-3 text-xs text-[#168267]">
                    <CheckCircle2 size={15} className="mt-0.5 shrink-0" />
                    <span className="flex-1">{notice}</span>
                    <button
                      type="button"
                      onClick={() => setNotice('')}
                      aria-label="Đóng thông báo"
                    >
                      <X size={14} />
                    </button>
                  </div>
                )}

                {permission === 'denied' && (
                  <div className="mt-4 rounded-xl bg-[#FFF8E8] p-4 text-xs leading-5 text-[#8A6415]">
                    Microphone chưa được cấp quyền. Hãy nhấn biểu tượng khóa trên thanh địa chỉ để
                    cho phép Microphone, hoặc tiếp tục nhập câu trả lời bằng văn bản ở bên dưới.
                  </div>
                )}

                {/* Transcript & Delivery Preview Box */}
                {mode === 'review' && (
                  <div className="mt-6 rounded-2xl border border-[#DFE6F5] bg-[#FAFBFF] p-4">
                    <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                      <label htmlFor="answer-transcript" className="text-xs font-bold">
                        Nội dung câu trả lời (có thể chỉnh sửa lỗi nhận dạng giọng nói)
                      </label>
                      <div className="flex flex-wrap items-center gap-1.5">
                        {deliveryPreview?.wpm != null && (
                          <Badge tone="teal">
                            <Gauge size={11} className="mr-1" />
                            {Math.round(deliveryPreview.wpm)} WPM
                          </Badge>
                        )}
                        {deliveryPreview?.audioDurationSec != null && (
                          <Badge tone="blue">
                            {formatTimer(deliveryPreview.audioDurationSec)}
                          </Badge>
                        )}
                        {deliveryPreview?.fillerWordCount != null &&
                          deliveryPreview.fillerWordCount > 0 && (
                            <Badge tone="amber">
                              {deliveryPreview.fillerWordCount} từ đệm
                            </Badge>
                          )}
                      </div>
                    </div>

                    <textarea
                      id="answer-transcript"
                      value={transcript}
                      onChange={(e) => setTranscript(e.target.value)}
                      rows={5}
                      placeholder="Nhập hoặc chỉnh sửa câu trả lời của bạn tại đây…"
                      className="w-full rounded-xl border border-[#DFE6F5] bg-white p-3 text-sm leading-6 outline-none focus:border-[#4557DB]"
                    />
                  </div>
                )}

                {/* Controls */}
                <div className="mt-8 flex flex-col items-center">
                  <input
                    ref={audioFileInputRef}
                    type="file"
                    accept="audio/*,.mp3,.wav,.m4a,.webm,.ogg,.flac"
                    onChange={(e) => void handleAudioFileSelected(e)}
                    className="hidden"
                  />

                  {/* Live Real-time Microphone Waveform Visualizer */}
                  {mode === 'recording' && (
                    <div className="mb-6 w-full max-w-md rounded-2xl border border-[#F3CDD2] bg-[#FFF8F9] px-4 py-3.5">
                      <div className="mb-2.5 flex items-center justify-between gap-2 text-[11px] font-semibold">
                        <span className="inline-flex items-center gap-1.5 text-[#C94C5C]">
                          <span className="h-2 w-2 animate-pulse rounded-full bg-[#D94E62]" />
                          Biểu đồ sóng âm trực tiếp
                        </span>
                        <span
                          className={`inline-flex items-center gap-1.5 rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                            hasAudioSignal
                              ? 'bg-[#E7F7F1] text-[#168267]'
                              : 'bg-[#FFF5DE] text-[#9B6B0B]'
                          }`}
                        >
                          <span
                            className={`h-1.5 w-1.5 rounded-full ${
                              hasAudioSignal ? 'bg-[#168267]' : 'bg-[#D69E2E]'
                            }`}
                          />
                          {hasAudioSignal
                            ? 'Micro đang nghe rõ'
                            : 'Chưa thấy tín hiệu — hãy nói gần hơn'}
                        </span>
                      </div>

                      <div
                        className="flex h-12 items-center justify-center gap-1"
                        aria-label="Biểu đồ sóng âm micro trực tiếp"
                      >
                        {liveBars.map((level, i) => (
                          <span
                            key={i}
                            className="w-1.5 rounded-full transition-[height,background-color] duration-75"
                            style={{
                              height: `${Math.max(5, Math.round(level * 44))}px`,
                              backgroundColor:
                                level > 0.14
                                  ? i % 3 === 0
                                    ? '#228A96'
                                    : '#D94E62'
                                  : '#E6D6D9',
                            }}
                          />
                        ))}
                      </div>

                      <div className="mt-2.5 flex items-center gap-2">
                        <span className="text-[10px] font-medium text-[#8793AD]">Âm lượng</span>
                        <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-[#F1E0E3]">
                          <div
                            className="h-full rounded-full bg-gradient-to-r from-[#4557DB] to-[#D94E62] transition-[width] duration-75"
                            style={{ width: `${micLevel}%` }}
                          />
                        </div>
                        <span className="w-7 text-right text-[10px] font-semibold tabular-nums text-[#657493]">
                          {micLevel}%
                        </span>
                      </div>
                    </div>
                  )}

                  <div className="flex items-center gap-3">
                    {mode === 'recording' ? (
                      <div className="relative">
                        <span className="si-mic-ripple" />
                        <span className="si-mic-ripple si-mic-ripple-delay" />
                        <button
                          type="button"
                          onClick={handleStopRecording}
                          aria-label="Dừng ghi âm"
                          className="relative z-10 grid h-[76px] w-[76px] place-items-center rounded-full bg-[#D94E62] text-white shadow-lg shadow-[#D94E62]/30 transition hover:scale-105"
                        >
                          <Pause size={26} fill="currentColor" />
                        </button>
                      </div>
                    ) : mode === 'uploading' ? (
                      <div className="grid h-[76px] w-[76px] place-items-center rounded-full bg-[#EEF1FF] text-[#4557DB] ring-8 ring-[#4557DB]/10">
                        <span className="h-7 w-7 animate-spin rounded-full border-[3px] border-[#CBD3FF] border-t-[#4557DB]" />
                      </div>
                    ) : mode === 'review' ? (
                      <>
                        <button
                          type="button"
                          onClick={() => void handleStartRecording()}
                          disabled={savingAnswer || requestingFollowUp || completing}
                          title="Ghi âm lại câu hỏi này"
                          aria-label="Ghi âm lại"
                          className="grid h-12 w-12 place-items-center rounded-full border border-[#DFE6F5] bg-white text-[#4557DB] transition hover:bg-[#F5F6FF] disabled:opacity-45"
                        >
                          <Mic size={20} />
                        </button>
                        <button
                          type="button"
                          onClick={() => audioFileInputRef.current?.click()}
                          disabled={savingAnswer || requestingFollowUp || completing}
                          title="Tải file ghi âm thay thế"
                          aria-label="Tải file ghi âm"
                          className="inline-flex h-12 items-center gap-1.5 rounded-full border border-[#DFE6F5] bg-white px-4 text-xs font-semibold text-[#52617E] transition hover:border-[#B7C3F1] hover:text-[#4557DB] disabled:opacity-45"
                        >
                          <Upload size={15} /> Tải file ghi âm
                        </button>
                      </>
                    ) : (
                      <button
                        type="button"
                        onClick={() => void handleStartRecording()}
                        aria-label="Bắt đầu ghi âm"
                        className="grid h-[76px] w-[76px] place-items-center rounded-full bg-[#4557DB] text-white shadow-lg shadow-[#4557DB]/25 ring-8 ring-[#4557DB]/10 transition hover:scale-105 hover:bg-[#3848BE] hover:ring-[#4557DB]/15"
                      >
                        <Mic size={28} />
                      </button>
                    )}
                  </div>

                  <p className="mt-5 text-sm font-bold text-[#18223F]">
                    {mode === 'recording'
                      ? `Đang ghi âm · ${formatTimer(seconds)}`
                      : mode === 'uploading'
                        ? 'Đang chuyển giọng nói thành văn bản…'
                        : mode === 'review'
                          ? 'Kiểm tra câu trả lời trước khi tiếp tục'
                          : 'Nhấn microphone để bắt đầu trả lời'}
                  </p>
                  <p className="mt-1 text-center text-xs text-[#8793AD]">
                    {mode === 'recording' ? (
                      <>
                        Nhấn nút dừng hoặc phím{' '}
                        <kbd className="rounded border border-[#DFE6F5] bg-[#F6F8FC] px-1.5 py-0.5 font-mono text-[10px] font-semibold text-[#52617E]">
                          Space
                        </kbd>{' '}
                        khi bạn đã trả lời xong.
                      </>
                    ) : mode === 'uploading' ? (
                      'Vui lòng đợi trong giây lát, không đóng trang.'
                    ) : mode === 'review' ? (
                      'Bạn có thể ghi âm lại, tải file ghi âm khác, chỉnh sửa văn bản hoặc lưu để chuyển câu.'
                    ) : (
                      <>
                        Nhấn{' '}
                        <kbd className="rounded border border-[#DFE6F5] bg-[#F6F8FC] px-1.5 py-0.5 font-mono text-[10px] font-semibold text-[#52617E]">
                          Space
                        </kbd>{' '}
                        để ghi âm nhanh, hoặc tải file ghi âm / nhập văn bản.
                      </>
                    )}
                  </p>

                  {mode === 'ready' && (
                    <div className="mt-4 flex flex-wrap items-center justify-center gap-2.5">
                      <button
                        type="button"
                        onClick={() => audioFileInputRef.current?.click()}
                        className="inline-flex items-center gap-1.5 rounded-xl border border-[#DFE6F5] bg-white px-3.5 py-2 text-xs font-semibold text-[#52617E] transition hover:border-[#B7C3F1] hover:text-[#4557DB]"
                      >
                        <Upload size={14} /> Tải file ghi âm
                      </button>
                      <button
                        type="button"
                        onClick={handleSwitchToTextMode}
                        className="inline-flex items-center gap-1.5 rounded-xl border border-[#DFE6F5] bg-white px-3.5 py-2 text-xs font-semibold text-[#52617E] transition hover:border-[#B7C3F1] hover:text-[#4557DB]"
                      >
                        <Keyboard size={14} /> Nhập câu trả lời bằng văn bản
                      </button>
                    </div>
                  )}

                  {mode === 'review' && (
                    <div className="mt-5 flex flex-wrap justify-center gap-2.5">
                      <SecondaryButton
                        onClick={() => {
                          setTranscript('');
                          setDeliveryPreview(null);
                          setMode('ready');
                        }}
                        disabled={savingAnswer || requestingFollowUp || completing}
                      >
                        <ArrowLeft size={14} /> Ghi lại
                      </SecondaryButton>

                      {canAskFollowUp && (
                        <SecondaryButton
                          onClick={() => void handleRequestFollowUp()}
                          disabled={savingAnswer || requestingFollowUp || completing}
                          className="!border-[#B8E2E6] !bg-[#F0FAFA] !text-[#1B737E] hover:!bg-[#E3F5F6]"
                        >
                          {requestingFollowUp ? (
                            <Loader2 size={14} className="animate-spin" />
                          ) : (
                            <MessageSquarePlus size={14} />
                          )}
                          Hỏi đào sâu (Follow-up)
                        </SecondaryButton>
                      )}

                      <PrimaryButton
                        onClick={() => void handleSaveAndNext()}
                        disabled={
                          savingAnswer ||
                          requestingFollowUp ||
                          completing ||
                          !transcript.trim()
                        }
                      >
                        {savingAnswer || completing ? (
                          <>
                            <Loader2 size={15} className="animate-spin" />
                            {isLastQuestion ? 'Đang gửi chấm điểm…' : 'Đang lưu…'}
                          </>
                        ) : (
                          <>
                            {isLastQuestion
                              ? 'Lưu & kết thúc chấm điểm'
                              : 'Lưu câu trả lời & tiếp tục'}{' '}
                            <ChevronRight size={15} />
                          </>
                        )}
                      </PrimaryButton>
                    </div>
                  )}
                </div>
              </div>
            )}

            {currentQuestion?.questionId != null && (mode === 'review' || currentQuestion.answered) && (
              <div className="flex flex-wrap items-center justify-between gap-2 rounded-b-3xl border-t border-[#EDF0F8] bg-[#FAFBFD]/70 px-6 py-3">
                <span className="text-[11px] font-medium text-[#7B88A3]">
                  Đánh giá chất lượng câu hỏi này:
                </span>
                <QuestionStarRating
                  questionId={currentQuestion.questionId}
                  compact
                  autoFetch
                />
              </div>
            )}
          </div>
        </section>

        {/* Right Sidebar */}
        <aside className="space-y-4">
          <div className="rounded-2xl border border-[#DFE6F5] bg-white p-4">
            <div className="mb-3 flex items-center justify-between">
              <h3 className="text-sm font-bold text-[#18223F]">Tiến trình câu hỏi</h3>
              <span className="text-[11px] font-semibold text-[#8793AD]">
                {answeredCount}/{questions.length} đã trả lời
              </span>
            </div>

            <div className="max-h-[420px] space-y-1.5 overflow-y-auto pr-1">
              {questions.map((q, i) => {
                const isCurrent = i === index;
                const isDone = Boolean(q.answered);
                const canJump =
                  (isDone || i < index) &&
                  !isCurrent &&
                  mode !== 'recording' &&
                  mode !== 'uploading' &&
                  !savingAnswer &&
                  !requestingFollowUp &&
                  !completing;

                return (
                  <button
                    key={q.sessionQuestionId}
                    type="button"
                    disabled={!canJump}
                    onClick={() => handleSelectQuestion(i)}
                    className={`flex w-full items-center gap-2.5 rounded-xl px-2.5 py-2 text-left transition ${
                      isCurrent
                        ? 'bg-[#EEF1FF]'
                        : canJump
                          ? 'bg-white hover:bg-[#F7F9FF]'
                          : 'cursor-default bg-white'
                    }`}
                  >
                    <span
                      className={`grid h-7 w-7 shrink-0 place-items-center rounded-lg text-[11px] font-bold ${
                        isDone && !isCurrent
                          ? 'bg-[#E7F7F1] text-[#168267]'
                          : isCurrent
                            ? 'bg-[#4557DB] text-white'
                            : 'bg-[#F0F3F8] text-[#8793AD]'
                      }`}
                    >
                      {isDone && !isCurrent ? <Check size={14} /> : String(i + 1).padStart(2, '0')}
                    </span>
                    <span className="min-w-0 flex-1">
                      <span className="flex items-center gap-1.5">
                        <b
                          className={`truncate text-xs ${
                            isCurrent ? 'text-[#4557DB]' : 'text-[#52617E]'
                          }`}
                        >
                          {i <= index || isDone
                            ? q.topicName || (q.isFollowUp ? 'Câu hỏi đào sâu' : `Câu ${i + 1}`)
                            : 'Câu hỏi tiếp theo'}
                        </b>
                        {q.isFollowUp && <Badge tone="teal">FU</Badge>}
                      </span>
                      <small className="block text-[10px] text-[#8793AD]">
                        {isDone
                          ? canJump
                            ? 'Đã lưu · bấm để xem lại'
                            : 'Đã lưu câu trả lời'
                          : isCurrent
                            ? 'Đang thực hiện'
                            : 'Chưa mở'}
                      </small>
                    </span>
                  </button>
                );
              })}
            </div>
          </div>

          <button
            type="button"
            onClick={() => void handleCompleteSession(true)}
            disabled={completing || mode === 'recording' || mode === 'uploading'}
            className={`flex w-full items-center justify-center gap-2 rounded-xl border px-4 py-3 text-xs font-bold transition disabled:cursor-not-allowed disabled:opacity-45 ${
              answeredCount > 0 || transcript.trim().length > 0
                ? 'border-[#4557DB] bg-[#EEF1FF] text-[#4557DB] hover:bg-[#E1E6FF]'
                : 'border-[#DFE6F5] bg-white text-[#657493] hover:border-[#B9C5F0] hover:text-[#18223F]'
            }`}
          >
            {completing ? (
              <Loader2 size={15} className="animate-spin" />
            ) : (
              <CheckCircle2 size={15} />
            )}
            Kết thúc & chấm điểm
          </button>
        </aside>
      </main>

      {/* Exit Modal */}
      {exitOpen && (
        <div className="fixed inset-0 z-50 grid place-items-center bg-[#111A32]/40 p-4">
          <div className="w-full max-w-md rounded-2xl bg-white p-6 shadow-2xl">
            <span className="grid h-11 w-11 place-items-center rounded-xl bg-[#FFF0F1] text-[#C94C5C]">
              <CircleAlert size={22} />
            </span>
            <h2 className="mt-4 text-lg font-bold">Bạn muốn rời phòng phỏng vấn?</h2>
            <p className="mt-2 text-sm leading-6 text-[#657493]">
              Bạn đã lưu {answeredCount}/{questions.length} câu trả lời. Bạn có thể nộp bài ngay để
              AI chấm điểm hoặc tạm rời về trang tổng quan.
            </p>
            <div className="mt-6 flex flex-wrap justify-end gap-2">
              <SecondaryButton onClick={() => setExitOpen(false)} disabled={completing}>
                Tiếp tục phỏng vấn
              </SecondaryButton>
              {answeredCount > 0 && (
                <PrimaryButton
                  onClick={() => void handleCompleteSession(true)}
                  disabled={completing}
                >
                  {completing ? 'Đang gửi…' : 'Kết thúc & chấm điểm'}
                </PrimaryButton>
              )}
              <button
                type="button"
                onClick={handleExitToDashboard}
                disabled={completing}
                className="rounded-xl bg-[#D94E62] px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-[#BD3E52] disabled:opacity-45"
              >
                Về tổng quan
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default function InterviewRoomPage() {
  return (
    <Suspense fallback={<RoomLoadingFallback />}>
      <InterviewRoomContent />
    </Suspense>
  );
}
