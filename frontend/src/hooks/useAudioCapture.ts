import { useEffect, useRef, useState } from 'react';

interface UseAudioCaptureOptions {
  sessionId?: string | null;
  enabled: boolean;
  chunkSeconds?: number;
  onError?: (message: string) => void;
}

function encodeWav(samples: Float32Array, sampleRate: number): Blob {
  const buffer = new ArrayBuffer(44 + samples.length * 2);
  const view = new DataView(buffer);

  const writeString = (offset: number, str: string) => {
    for (let i = 0; i < str.length; i++) {
      view.setUint8(offset + i, str.charCodeAt(i));
    }
  };

  writeString(0, 'RIFF');
  view.setUint32(4, 36 + samples.length * 2, true);
  writeString(8, 'WAVE');
  writeString(12, 'fmt ');
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true); // PCM
  view.setUint16(22, 1, true); // Mono
  view.setUint32(24, sampleRate, true);
  view.setUint32(28, sampleRate * 2, true);
  view.setUint16(32, 2, true);
  view.setUint16(34, 16, true);
  writeString(36, 'data');
  view.setUint32(40, samples.length * 2, true);

  let offset = 44;
  for (let i = 0; i < samples.length; i++, offset += 2) {
    const s = Math.max(-1, Math.min(1, samples[i]));
    view.setInt16(offset, s < 0 ? s * 0x8000 : s * 0x7fff, true);
  }

  return new Blob([view], { type: 'audio/wav' });
}

export function useAudioCapture({
  sessionId,
  enabled,
  chunkSeconds = 3,
  onError,
}: UseAudioCaptureOptions) {
  const [micActive, setMicActive] = useState(false);
  const startTimeRef = useRef<number>(Date.now());

  useEffect(() => {
    if (!enabled || !sessionId) {
      setMicActive(false);
      return;
    }

    if (typeof navigator === 'undefined' || !navigator.mediaDevices?.getUserMedia) {
      return;
    }

    let cancelled = false;
    let stream: MediaStream | null = null;
    let audioCtx: AudioContext | null = null;
    let processor: ScriptProcessorNode | null = null;
    let source: MediaStreamAudioSourceNode | null = null;
    let chunks: Float32Array[] = [];
    let totalSamples = 0;
    let timer: ReturnType<typeof setInterval> | null = null;

    startTimeRef.current = Date.now();

    const flushAudio = async () => {
      if (cancelled || !audioCtx || totalSamples === 0) return;
      const merged = new Float32Array(totalSamples);
      let offset = 0;
      for (const c of chunks) {
        merged.set(c, offset);
        offset += c.length;
      }
      chunks = [];
      totalSamples = 0;

      const wavBlob = encodeWav(merged, audioCtx.sampleRate);
      const elapsedSeconds = Math.max(0, (Date.now() - startTimeRef.current) / 1000 - chunkSeconds);
      const formData = new FormData();
      formData.append('file', wavBlob, 'chunk.wav');
      formData.append('start_seconds', String(elapsedSeconds.toFixed(2)));

      try {
        await fetch(`/api/sessions/${sessionId}/voice/audio`, {
          method: 'POST',
          body: formData,
        });
      } catch (err) {
        console.error('Failed to upload audio chunk', err);
      }
    };

    (async () => {
      try {
        stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        if (cancelled) {
          stream.getTracks().forEach((t) => t.stop());
          return;
        }
        const AudioCtx = window.AudioContext || (window as any).webkitAudioContext;
        audioCtx = new AudioCtx({ sampleRate: 16000 });
        source = audioCtx.createMediaStreamSource(stream);
        processor = audioCtx.createScriptProcessor(4096, 1, 1);

        processor.onaudioprocess = (e) => {
          if (cancelled) return;
          const input = e.inputBuffer.getChannelData(0);
          chunks.push(new Float32Array(input));
          totalSamples += input.length;
        };

        source.connect(processor);
        processor.connect(audioCtx.destination);
        setMicActive(true);
        timer = setInterval(flushAudio, chunkSeconds * 1000);
      } catch (err: any) {
        setMicActive(false);
        if (onError && !cancelled) {
          onError(err?.message || 'Microphone permission denied or unavailable.');
        }
      }
    })();

    return () => {
      cancelled = true;
      setMicActive(false);
      if (timer) clearInterval(timer);
      if (processor) processor.disconnect();
      if (source) source.disconnect();
      if (audioCtx) audioCtx.close().catch(() => {});
      if (stream) stream.getTracks().forEach((t) => t.stop());
    };
  }, [sessionId, enabled, chunkSeconds, onError]);

  return { micActive };
}
